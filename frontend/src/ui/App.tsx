import React, { useMemo, useState, useEffect } from 'react'

type RunStatus = 'queued' | 'running' | 'failed' | 'succeeded'

type RunEvent = {
  ts: number
  stage: string
  message: string
  data: Record<string, any>
}

const API_BASE = import.meta.env.VITE_API_BASE as string

function fmtTime(ts: number) {
  const d = new Date(ts * 1000)
  return d.toLocaleTimeString()
}

export default function App() {
  const [files, setFiles] = useState<FileList | null>(null)
  const [runId, setRunId] = useState<string | null>(null)
  const [events, setEvents] = useState<RunEvent[]>([])
  const [status, setStatus] = useState<RunStatus | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [stageArtifacts, setStageArtifacts] = useState<Record<string, { logical: string, content: string }[]>>({})

  const [provider, setProvider] = useState<string>('openai')
  const [model, setModel] = useState<string>('gpt-4.1-mini')
  const [mode, setMode] = useState<string>('single')
  const [debateMode, setDebateMode] = useState<boolean>(false)

  const [artifacts, setArtifacts] = useState<Record<string, string[]> | null>(null)
  const [artifactView, setArtifactView] = useState<{ logical: string, content: string } | null>(null)

  const canStart = useMemo(() => files && files.length > 0 && !runId, [files, runId])
  const downloadUrl = runId ? `${API_BASE}/runs/${runId}/download` : null

  const presetModels = [
    'gpt-5.0',
    'gpt-4.1',
    'gpt-4.1-turbo',
    'gpt-4.1-mini',
    'o3',
    'o3-mini',
    'gpt-4.0-mini',
    'gpt-3.5-turbo',
  ]
  const selectedModelOption = presetModels.includes(model) ? model : 'custom'
  const [customModel, setCustomModel] = useState<string>(presetModels.includes(model) ? '' : model)

  const stageOutputs = useMemo(() => {
    const order: string[] = []
    const seen = new Set<string>()
    const latestByStage: Record<string, RunEvent> = {}
    const outputByStage: Record<string, RunEvent> = {}

    for (const e of events) {
      if (!seen.has(e.stage)) {
        seen.add(e.stage)
        order.push(e.stage)
      }
      latestByStage[e.stage] = e

      const arts = Array.isArray(e.data?.artifacts) ? e.data.artifacts : []
      if (arts.length > 0 && e.message === 'Agent output ready') {
        outputByStage[e.stage] = e
      }
    }

    return order.map((stage) => ({
      stage,
      latest: latestByStage[stage],
      output: outputByStage[stage],
    }))
  }, [events])

  const heavyArtifactKeys = useMemo(
    () => new Set(['generated_files', 'runtime_repo_dir', 'runtime_report', 'backend_test_report', 'patches']),
    [],
  )

  // Auto-load "safe" artifacts per stage when output-ready arrives.
  useEffect(() => {
    stageOutputs.forEach(({ stage, output }) => {
      if (!output) return
      if (stageArtifacts[stage]) return
      const arts = Array.isArray(output.data?.artifacts) ? output.data.artifacts : []
      const safeArts = arts.filter((k: string) => !heavyArtifactKeys.has(k))
      if (safeArts.length > 0 && runId) loadStageArtifacts(stage, safeArts)
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [stageOutputs, runId])

  async function startRun() {
    if (!files || files.length === 0) return
    setError(null)
    const fd = new FormData()
    Array.from(files).forEach(f => fd.append('files', f))
    fd.append('llm_provider', provider)
    fd.append('llm_model', model)
    fd.append('mode', mode)
    fd.append('debate_mode', debateMode ? 'true' : 'false')

    const res = await fetch(`${API_BASE}/runs`, { method: 'POST', body: fd })
    if (!res.ok) {
      setError(`Failed to start run: ${res.status}`)
      return
    }
    const j = await res.json()
    setRunId(j.run_id)
    setStatus('queued')
    setEvents([])
    setArtifacts(null)
    setArtifactView(null)
    streamEvents(j.run_id)
  }

  function streamEvents(id: string) {
    const es = new EventSource(`${API_BASE}/runs/${id}/events`)
    es.onmessage = (ev) => {
      try {
        const parsed = JSON.parse(ev.data) as RunEvent
        setEvents(prev => [...prev, parsed])
        setStatus(prev => (prev === 'failed' || prev === 'succeeded') ? prev : 'running')
      } catch {
        // ignore
      }
    }
    es.addEventListener('done', async (ev: any) => {
      const st = (ev.data || '').toString() as RunStatus
      setStatus(st)
      es.close()
      if (st === 'succeeded') {
        await refreshArtifacts(id)
      }
    })
  }

  async function refreshArtifacts(id: string) {
    const res = await fetch(`${API_BASE}/runs/${id}/artifacts`)
    if (!res.ok) return
    const j = await res.json()
    setArtifacts(j.artifacts)
  }

  async function openArtifact(logical: string) {
    if (!runId) return
    const res = await fetch(`${API_BASE}/runs/${runId}/artifacts/${logical}`)
    if (!res.ok) return
    const ct = res.headers.get('content-type') || ''
    if (ct.includes('application/json')) {
      const j = await res.json()
      setArtifactView({ logical, content: JSON.stringify(j, null, 2) })
    } else {
      const t = await res.text()
      setArtifactView({ logical, content: t })
    }
  }

  function reset() {
    setFiles(null)
    setRunId(null)
    setEvents([])
    setStatus(null)
    setArtifacts(null)
    setArtifactView(null)
    setError(null)
    setStageArtifacts({})
  }

  async function loadStageArtifacts(stage: string, logicals: string[]) {
    if (!runId) return
    const loaded: { logical: string, content: string }[] = []
    for (const logical of logicals.slice(0, 6)) { // cap per stage to keep UI responsive
      const res = await fetch(`${API_BASE}/runs/${runId}/artifacts/${logical}`)
      if (!res.ok) continue
      const ct = res.headers.get('content-type') || ''
      if (ct.includes('application/json')) {
        const j = await res.json()
        loaded.push({ logical, content: JSON.stringify(j, null, 2) })
      } else {
        const t = await res.text()
        loaded.push({ logical, content: t })
      }
    }
    setStageArtifacts(prev => ({ ...prev, [stage]: loaded }))
  }

  return (
    <div style={{
      fontFamily: 'ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial',
      minHeight: '100vh',
      padding: 24,
      background: 'linear-gradient(180deg, #eff6ff 0%, #ffffff 40%, #ffffff 100%)',
    }}>
      <div style={{ maxWidth: 1200, margin: '0 auto' }}>
        <div style={{
          borderRadius: 16,
          padding: '18px 18px',
          background: 'linear-gradient(90deg, #0b4cc2 0%, #1d4ed8 55%, #3b82f6 100%)',
          color: 'white',
          boxShadow: '0 10px 30px rgba(29,78,216,0.18)',
        }}>
          <div style={{ fontSize: 20, fontWeight: 800, letterSpacing: 0.2 }}>RFP Autopilot Agents</div>
          <div style={{ opacity: 0.92, marginTop: 6 }}>
        Upload RFP docs, run autonomous LLM agents per stage, inspect artifacts, and download the generated mixed codebase.
          </div>
        </div>

      {!runId && (
        <div style={{
          border: '1px solid #dbeafe',
          borderRadius: 16,
          padding: 18,
          marginTop: 16,
          background: 'white',
          boxShadow: '0 8px 22px rgba(15,23,42,0.06)',
        }}>
          <h2 style={{ marginTop: 0, fontSize: 16 }}>1) Configure + Upload</h2>

          <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 12, marginBottom: 12 }}>
            <label>
              <div style={{ fontSize: 13, color: '#666' }}>LLM provider</div>
              <select value={provider} onChange={(e) => setProvider(e.target.value)} style={{ width: '100%', padding: 8 }}>
                <option value="openai">openai</option>
                <option value="none">none (fallback)</option>
              </select>
            </label>
            <label>
              <div style={{ fontSize: 13, color: '#666' }}>Model</div>
              <select
                value={selectedModelOption}
                onChange={(e) => {
                  const v = e.target.value
                  if (v === 'custom') {
                    setModel(customModel || '')
                  } else {
                    setModel(v)
                  }
                }}
                style={{ width: '100%', padding: 8 }}
              >
                {presetModels.map((m) => <option key={m} value={m}>{m}</option>)}
                <option value="custom">custom…</option>
              </select>
              {selectedModelOption === 'custom' && (
                <input
                  value={customModel}
                  onChange={(e) => {
                    setCustomModel(e.target.value)
                    setModel(e.target.value)
                  }}
                  placeholder="Enter model name (e.g., custom endpoint id)"
                  style={{ width: '100%', padding: 8, marginTop: 6 }}
                />
              )}
            </label>
            <label>
              <div style={{ fontSize: 13, color: '#666' }}>Run mode</div>
              <select value={mode} onChange={(e) => setMode(e.target.value)} style={{ width: '100%', padding: 8 }}>
                <option value="single">single</option>
                <option value="distributed">distributed (redis+worker)</option>
              </select>
            </label>
          </div>

          <label style={{ display: 'flex', gap: 8, alignItems: 'center', marginBottom: 12 }}>
            <input type="checkbox" checked={debateMode} onChange={(e) => setDebateMode(e.target.checked)} />
            <span>Enable debate mode (agent runs a challenger pass)</span>
          </label>

          <input type="file" multiple accept=".txt,.md,.pdf,.doc,.docx" onChange={(e) => setFiles(e.target.files)} />
          <div style={{ marginTop: 12 }}>
            <button disabled={!canStart} onClick={startRun} style={{ padding: '10px 14px' }}>
              Start pipeline
            </button>
          </div>
          {error && <p style={{ color: 'crimson' }}>{error}</p>}
          <p style={{ fontSize: 13, color: '#666' }}>
            Tip: upload a .txt version of the RFP for best extraction quality.
          </p>
        </div>
      )}

      {runId && (
        <div style={{ display: 'grid', gridTemplateColumns: '1.35fr 0.65fr', gap: 16, marginTop: 16 }}>
          <div style={{
            border: '1px solid #dbeafe',
            borderRadius: 16,
            padding: 18,
            background: 'white',
            boxShadow: '0 8px 22px rgba(15,23,42,0.06)',
          }}>
            <h2 style={{ marginTop: 0, fontSize: 16 }}>2) Live pipeline</h2>
            <div style={{ marginBottom: 8 }}><strong>Run ID:</strong> <code>{runId}</code></div>
            <div style={{ marginBottom: 12 }}><strong>Status:</strong> {status || 'unknown'}</div>

            <div style={{ height: 360, overflow: 'auto', background: '#f8fafc', borderRadius: 12, padding: 12, border: '1px solid #e2e8f0' }}>
              {events.length === 0 && <div style={{ color: '#777' }}>Waiting for events...</div>}
              {events.map((e, i) => (
                <div key={i} style={{ padding: '8px 0', borderBottom: '1px solid #eee' }}>
                  <div style={{ display: 'flex', gap: 10, alignItems: 'baseline' }}>
                    <span style={{ fontSize: 12, color: '#666' }}>{fmtTime(e.ts)}</span>
                    <span style={{ fontWeight: 600 }}>{e.stage}</span>
                  </div>
                  <div style={{ color: '#333' }}>{e.data?.summary || e.message}</div>
                  {Array.isArray(e.data?.artifacts) && e.data.artifacts.length > 0 && (
                    <div style={{ marginTop: 4, fontSize: 12, color: '#555' }}>
                      Artifacts: {e.data.artifacts.slice(0, 8).join(', ')}
                    </div>
                  )}
                  {Array.isArray(e.data?.questions) && e.data.questions.length > 0 && (
                    <div style={{ marginTop: 4, fontSize: 12, color: '#555' }}>
                      Questions: {e.data.questions.slice(0, 3).join(' | ')}
                    </div>
                  )}
                  {Array.isArray(e.data?.risks) && e.data.risks.length > 0 && (
                    <div style={{ marginTop: 4, fontSize: 12, color: '#b85c00' }}>
                      Risks: {e.data.risks.slice(0, 3).join(' | ')}
                    </div>
                  )}
                </div>
              ))}
            </div>

            <div style={{ marginTop: 12, display: 'flex', gap: 10 }}>
              <button onClick={() => refreshArtifacts(runId)} style={{ padding: '10px 14px' }}>
                Refresh artifacts
              </button>
              <button onClick={reset} style={{ padding: '10px 14px' }}>
                New run
              </button>
            </div>

            <div style={{ marginTop: 16, borderTop: '1px solid #e2e8f0', paddingTop: 16 }}>
              <h2 style={{ marginTop: 0, fontSize: 16 }}>3) Stage Outputs (Raw)</h2>
              {stageOutputs.length === 0 && <div style={{ color: '#777' }}>No stage outputs yet.</div>}
              {stageOutputs.map(({ stage, latest, output }) => {
                const ev = output || latest
                const arts = Array.isArray(output?.data?.artifacts) ? output!.data.artifacts : []
                const loaded = stageArtifacts[stage]
                return (
                  <details
                    key={stage}
                    style={{ marginBottom: 10, border: '1px solid #e2e8f0', borderRadius: 12, padding: 12, background: '#ffffff' }}
                    onToggle={(e) => {
                      const isOpen = (e.target as HTMLDetailsElement).open
                      if (!isOpen) return
                      if (loaded) return
                      if (arts.length === 0) return
                      // avoid auto-loading huge artifacts without an explicit click
                      const safeArts = arts.filter((k: string) => !heavyArtifactKeys.has(k))
                      if (safeArts.length > 0) loadStageArtifacts(stage, safeArts)
                    }}
                  >
                    <summary style={{ cursor: 'pointer', fontWeight: 700, color: '#0f172a' }}>{stage}</summary>

                    {arts.length === 0 && (
                      <div style={{ marginTop: 8, color: '#334155' }}>{ev?.message || 'No output yet'}</div>
                    )}

                    {arts.length > 0 && (
                      <div style={{ marginTop: 8 }}>
                        <div style={{ fontSize: 12, color: '#475569' }}>
                          Output artifacts: {arts.join(', ')}
                        </div>
                        <div style={{ marginTop: 8, display: 'flex', gap: 8, flexWrap: 'wrap' }}>
                          <button
                            style={{ padding: '6px 10px' }}
                            onClick={() => loadStageArtifacts(stage, arts)}
                          >
                            Load all outputs
                          </button>
                          <button
                            style={{ padding: '6px 10px' }}
                            onClick={() => setStageArtifacts(prev => ({ ...prev, [stage]: [] }))}
                          >
                            Clear
                          </button>
                        </div>

                        {!loaded && <div style={{ marginTop: 8, fontSize: 12, color: '#64748b' }}>Loading outputs…</div>}

                        {loaded && loaded.length > 0 && (
                          <div style={{ marginTop: 10 }}>
                            {loaded.map((a) => (
                              <details key={a.logical} open style={{ marginBottom: 10, border: '1px solid #dbeafe', borderRadius: 10, padding: 10, background: '#f8fafc' }}>
                                <summary style={{ cursor: 'pointer', fontWeight: 700, fontSize: 13 }}>{a.logical}</summary>
                                <pre style={{ whiteSpace: 'pre-wrap', background: '#0b1020', color: '#d6e1ff', padding: 10, borderRadius: 8, overflow: 'auto', maxHeight: 420, marginTop: 8 }}>
{a.content}
                                </pre>
                              </details>
                            ))}
                          </div>
                        )}
                      </div>
                    )}
                  </details>
                )
              })}
            </div>
          </div>

          <div style={{
            border: '1px solid #dbeafe',
            borderRadius: 16,
            padding: 18,
            background: 'white',
            boxShadow: '0 8px 22px rgba(15,23,42,0.06)',
          }}>
            <h2 style={{ marginTop: 0, fontSize: 16 }}>4) Artifacts + Download</h2>
            {status === 'succeeded' ? (
              <>
                <a href={downloadUrl!}><button style={{ padding: '10px 14px' }}>Download ZIP</button></a>
              </>
            ) : (
              <p style={{ color: '#666' }}>ZIP will be available when the run succeeds.</p>
            )}

            <div style={{ marginTop: 16 }}>
              <h3 style={{ margin: '12px 0' }}>Artifacts</h3>
              {!artifacts && <div style={{ color: '#777' }}>No artifacts loaded yet.</div>}
              {artifacts && (
                <div style={{ maxHeight: 260, overflow: 'auto', border: '1px solid #eee', borderRadius: 8, padding: 10 }}>
                  {Object.keys(artifacts).sort().map((k) => (
                    <div key={k} style={{ marginBottom: 8 }}>
                      <button onClick={() => openArtifact(k)} style={{ padding: '6px 10px' }}>
                        Open latest: {k}
                      </button>
                      <div style={{ fontSize: 12, color: '#666', marginTop: 4 }}>
                        {artifacts[k].length} version(s)
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div style={{ marginTop: 14 }}>
              {!artifactView && <div style={{ fontSize: 12, color: '#64748b' }}>Select an artifact to preview it here.</div>}
              {artifactView && (
                <div style={{ marginTop: 10 }}>
                  <div style={{ fontWeight: 800, fontSize: 13, marginBottom: 8 }}>{artifactView.logical}</div>
                  <pre style={{ whiteSpace: 'pre-wrap', background: '#0b1020', color: '#d6e1ff', padding: 12, borderRadius: 10, overflow: 'auto', maxHeight: 420 }}>
{artifactView.content}
                  </pre>
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      <div style={{ marginTop: 24, color: '#666', fontSize: 13 }}>
        Backend API: <code>{API_BASE}</code>
      </div>
      </div>
    </div>
  )
}
