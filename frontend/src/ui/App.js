import { jsx as _jsx, jsxs as _jsxs, Fragment as _Fragment } from "react/jsx-runtime";
import { useMemo, useState, useEffect } from 'react';
const API_BASE = import.meta.env.VITE_API_BASE;
function fmtTime(ts) {
    const d = new Date(ts * 1000);
    return d.toLocaleTimeString();
}
export default function App() {
    const [files, setFiles] = useState(null);
    const [runId, setRunId] = useState(null);
    const [events, setEvents] = useState([]);
    const [status, setStatus] = useState(null);
    const [error, setError] = useState(null);
    const [stageArtifacts, setStageArtifacts] = useState({});
    const [provider, setProvider] = useState('openai');
    const [model, setModel] = useState('gpt-4.1-mini');
    const [mode, setMode] = useState('single');
    const [debateMode, setDebateMode] = useState(false);
    const [artifacts, setArtifacts] = useState(null);
    const [artifactView, setArtifactView] = useState(null);
    const canStart = useMemo(() => files && files.length > 0 && !runId, [files, runId]);
    const downloadUrl = runId ? `${API_BASE}/runs/${runId}/download` : null;
    const presetModels = [
        'gpt-5.0',
        'gpt-4.1',
        'gpt-4.1-turbo',
        'gpt-4.1-mini',
        'o3',
        'o3-mini',
        'gpt-4.0-mini',
        'gpt-3.5-turbo',
    ];
    const selectedModelOption = presetModels.includes(model) ? model : 'custom';
    const [customModel, setCustomModel] = useState(presetModels.includes(model) ? '' : model);
    const stageOutputs = useMemo(() => {
        const order = [];
        const seen = new Set();
        const latestByStage = {};
        const outputByStage = {};
        for (const e of events) {
            if (!seen.has(e.stage)) {
                seen.add(e.stage);
                order.push(e.stage);
            }
            latestByStage[e.stage] = e;
            const arts = Array.isArray(e.data?.artifacts) ? e.data.artifacts : [];
            if (arts.length > 0 && e.message === 'Agent output ready') {
                outputByStage[e.stage] = e;
            }
        }
        return order.map((stage) => ({
            stage,
            latest: latestByStage[stage],
            output: outputByStage[stage],
        }));
    }, [events]);
    const heavyArtifactKeys = useMemo(() => new Set(['generated_files', 'runtime_repo_dir', 'runtime_report', 'backend_test_report', 'patches']), []);
    // Auto-load "safe" artifacts per stage when output-ready arrives.
    useEffect(() => {
        stageOutputs.forEach(({ stage, output }) => {
            if (!output)
                return;
            if (stageArtifacts[stage])
                return;
            const arts = Array.isArray(output.data?.artifacts) ? output.data.artifacts : [];
            const safeArts = arts.filter((k) => !heavyArtifactKeys.has(k));
            if (safeArts.length > 0 && runId)
                loadStageArtifacts(stage, safeArts);
        });
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [stageOutputs, runId]);
    async function startRun() {
        if (!files || files.length === 0)
            return;
        setError(null);
        const fd = new FormData();
        Array.from(files).forEach(f => fd.append('files', f));
        fd.append('llm_provider', provider);
        fd.append('llm_model', model);
        fd.append('mode', mode);
        fd.append('debate_mode', debateMode ? 'true' : 'false');
        const res = await fetch(`${API_BASE}/runs`, { method: 'POST', body: fd });
        if (!res.ok) {
            setError(`Failed to start run: ${res.status}`);
            return;
        }
        const j = await res.json();
        setRunId(j.run_id);
        setStatus('queued');
        setEvents([]);
        setArtifacts(null);
        setArtifactView(null);
        streamEvents(j.run_id);
    }
    function streamEvents(id) {
        const es = new EventSource(`${API_BASE}/runs/${id}/events`);
        es.onmessage = (ev) => {
            try {
                const parsed = JSON.parse(ev.data);
                setEvents(prev => [...prev, parsed]);
                setStatus(prev => (prev === 'failed' || prev === 'succeeded') ? prev : 'running');
            }
            catch {
                // ignore
            }
        };
        es.addEventListener('done', async (ev) => {
            const st = (ev.data || '').toString();
            setStatus(st);
            es.close();
            if (st === 'succeeded') {
                await refreshArtifacts(id);
            }
        });
    }
    async function refreshArtifacts(id) {
        const res = await fetch(`${API_BASE}/runs/${id}/artifacts`);
        if (!res.ok)
            return;
        const j = await res.json();
        setArtifacts(j.artifacts);
    }
    async function openArtifact(logical) {
        if (!runId)
            return;
        const res = await fetch(`${API_BASE}/runs/${runId}/artifacts/${logical}`);
        if (!res.ok)
            return;
        const ct = res.headers.get('content-type') || '';
        if (ct.includes('application/json')) {
            const j = await res.json();
            setArtifactView({ logical, content: JSON.stringify(j, null, 2) });
        }
        else {
            const t = await res.text();
            setArtifactView({ logical, content: t });
        }
    }
    function reset() {
        setFiles(null);
        setRunId(null);
        setEvents([]);
        setStatus(null);
        setArtifacts(null);
        setArtifactView(null);
        setError(null);
        setStageArtifacts({});
    }
    async function loadStageArtifacts(stage, logicals) {
        if (!runId)
            return;
        const loaded = [];
        for (const logical of logicals.slice(0, 6)) { // cap per stage to keep UI responsive
            const res = await fetch(`${API_BASE}/runs/${runId}/artifacts/${logical}`);
            if (!res.ok)
                continue;
            const ct = res.headers.get('content-type') || '';
            if (ct.includes('application/json')) {
                const j = await res.json();
                loaded.push({ logical, content: JSON.stringify(j, null, 2) });
            }
            else {
                const t = await res.text();
                loaded.push({ logical, content: t });
            }
        }
        setStageArtifacts(prev => ({ ...prev, [stage]: loaded }));
    }
    return (_jsx("div", { style: {
            fontFamily: 'ui-sans-serif, system-ui, -apple-system, Segoe UI, Roboto, Helvetica, Arial',
            minHeight: '100vh',
            padding: 24,
            background: 'linear-gradient(180deg, #eff6ff 0%, #ffffff 40%, #ffffff 100%)',
        }, children: _jsxs("div", { style: { maxWidth: 1200, margin: '0 auto' }, children: [_jsxs("div", { style: {
                        borderRadius: 16,
                        padding: '18px 18px',
                        background: 'linear-gradient(90deg, #0b4cc2 0%, #1d4ed8 55%, #3b82f6 100%)',
                        color: 'white',
                        boxShadow: '0 10px 30px rgba(29,78,216,0.18)',
                    }, children: [_jsx("div", { style: { fontSize: 20, fontWeight: 800, letterSpacing: 0.2 }, children: "RFP Autopilot Agents" }), _jsx("div", { style: { opacity: 0.92, marginTop: 6 }, children: "Upload RFP docs, run autonomous LLM agents per stage, inspect artifacts, and download the generated mixed codebase." })] }), !runId && (_jsxs("div", { style: {
                        border: '1px solid #dbeafe',
                        borderRadius: 16,
                        padding: 18,
                        marginTop: 16,
                        background: 'white',
                        boxShadow: '0 8px 22px rgba(15,23,42,0.06)',
                    }, children: [_jsx("h2", { style: { marginTop: 0, fontSize: 16 }, children: "1) Configure + Upload" }), _jsxs("div", { style: { display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gap: 12, marginBottom: 12 }, children: [_jsxs("label", { children: [_jsx("div", { style: { fontSize: 13, color: '#666' }, children: "LLM provider" }), _jsxs("select", { value: provider, onChange: (e) => setProvider(e.target.value), style: { width: '100%', padding: 8 }, children: [_jsx("option", { value: "openai", children: "openai" }), _jsx("option", { value: "none", children: "none (fallback)" })] })] }), _jsxs("label", { children: [_jsx("div", { style: { fontSize: 13, color: '#666' }, children: "Model" }), _jsxs("select", { value: selectedModelOption, onChange: (e) => {
                                                const v = e.target.value;
                                                if (v === 'custom') {
                                                    setModel(customModel || '');
                                                }
                                                else {
                                                    setModel(v);
                                                }
                                            }, style: { width: '100%', padding: 8 }, children: [presetModels.map((m) => _jsx("option", { value: m, children: m }, m)), _jsx("option", { value: "custom", children: "custom\u2026" })] }), selectedModelOption === 'custom' && (_jsx("input", { value: customModel, onChange: (e) => {
                                                setCustomModel(e.target.value);
                                                setModel(e.target.value);
                                            }, placeholder: "Enter model name (e.g., custom endpoint id)", style: { width: '100%', padding: 8, marginTop: 6 } }))] }), _jsxs("label", { children: [_jsx("div", { style: { fontSize: 13, color: '#666' }, children: "Run mode" }), _jsxs("select", { value: mode, onChange: (e) => setMode(e.target.value), style: { width: '100%', padding: 8 }, children: [_jsx("option", { value: "single", children: "single" }), _jsx("option", { value: "distributed", children: "distributed (redis+worker)" })] })] })] }), _jsxs("label", { style: { display: 'flex', gap: 8, alignItems: 'center', marginBottom: 12 }, children: [_jsx("input", { type: "checkbox", checked: debateMode, onChange: (e) => setDebateMode(e.target.checked) }), _jsx("span", { children: "Enable debate mode (agent runs a challenger pass)" })] }), _jsx("input", { type: "file", multiple: true, accept: ".txt,.md,.pdf,.doc,.docx", onChange: (e) => setFiles(e.target.files) }), _jsx("div", { style: { marginTop: 12 }, children: _jsx("button", { disabled: !canStart, onClick: startRun, style: { padding: '10px 14px' }, children: "Start pipeline" }) }), error && _jsx("p", { style: { color: 'crimson' }, children: error }), _jsx("p", { style: { fontSize: 13, color: '#666' }, children: "Tip: upload a .txt version of the RFP for best extraction quality." })] })), runId && (_jsxs("div", { style: { display: 'grid', gridTemplateColumns: '1.35fr 0.65fr', gap: 16, marginTop: 16 }, children: [_jsxs("div", { style: {
                                border: '1px solid #dbeafe',
                                borderRadius: 16,
                                padding: 18,
                                background: 'white',
                                boxShadow: '0 8px 22px rgba(15,23,42,0.06)',
                            }, children: [_jsx("h2", { style: { marginTop: 0, fontSize: 16 }, children: "2) Live pipeline" }), _jsxs("div", { style: { marginBottom: 8 }, children: [_jsx("strong", { children: "Run ID:" }), " ", _jsx("code", { children: runId })] }), _jsxs("div", { style: { marginBottom: 12 }, children: [_jsx("strong", { children: "Status:" }), " ", status || 'unknown'] }), _jsxs("div", { style: { height: 360, overflow: 'auto', background: '#f8fafc', borderRadius: 12, padding: 12, border: '1px solid #e2e8f0' }, children: [events.length === 0 && _jsx("div", { style: { color: '#777' }, children: "Waiting for events..." }), events.map((e, i) => (_jsxs("div", { style: { padding: '8px 0', borderBottom: '1px solid #eee' }, children: [_jsxs("div", { style: { display: 'flex', gap: 10, alignItems: 'baseline' }, children: [_jsx("span", { style: { fontSize: 12, color: '#666' }, children: fmtTime(e.ts) }), _jsx("span", { style: { fontWeight: 600 }, children: e.stage })] }), _jsx("div", { style: { color: '#333' }, children: e.data?.summary || e.message }), Array.isArray(e.data?.artifacts) && e.data.artifacts.length > 0 && (_jsxs("div", { style: { marginTop: 4, fontSize: 12, color: '#555' }, children: ["Artifacts: ", e.data.artifacts.slice(0, 8).join(', ')] })), Array.isArray(e.data?.questions) && e.data.questions.length > 0 && (_jsxs("div", { style: { marginTop: 4, fontSize: 12, color: '#555' }, children: ["Questions: ", e.data.questions.slice(0, 3).join(' | ')] })), Array.isArray(e.data?.risks) && e.data.risks.length > 0 && (_jsxs("div", { style: { marginTop: 4, fontSize: 12, color: '#b85c00' }, children: ["Risks: ", e.data.risks.slice(0, 3).join(' | ')] }))] }, i)))] }), _jsxs("div", { style: { marginTop: 12, display: 'flex', gap: 10 }, children: [_jsx("button", { onClick: () => refreshArtifacts(runId), style: { padding: '10px 14px' }, children: "Refresh artifacts" }), _jsx("button", { onClick: reset, style: { padding: '10px 14px' }, children: "New run" })] }), _jsxs("div", { style: { marginTop: 16, borderTop: '1px solid #e2e8f0', paddingTop: 16 }, children: [_jsx("h2", { style: { marginTop: 0, fontSize: 16 }, children: "3) Stage Outputs (Raw)" }), stageOutputs.length === 0 && _jsx("div", { style: { color: '#777' }, children: "No stage outputs yet." }), stageOutputs.map(({ stage, latest, output }) => {
                                            const ev = output || latest;
                                            const arts = Array.isArray(output?.data?.artifacts) ? output.data.artifacts : [];
                                            const loaded = stageArtifacts[stage];
                                            return (_jsxs("details", { style: { marginBottom: 10, border: '1px solid #e2e8f0', borderRadius: 12, padding: 12, background: '#ffffff' }, onToggle: (e) => {
                                                    const isOpen = e.target.open;
                                                    if (!isOpen)
                                                        return;
                                                    if (loaded)
                                                        return;
                                                    if (arts.length === 0)
                                                        return;
                                                    // avoid auto-loading huge artifacts without an explicit click
                                                    const safeArts = arts.filter((k) => !heavyArtifactKeys.has(k));
                                                    if (safeArts.length > 0)
                                                        loadStageArtifacts(stage, safeArts);
                                                }, children: [_jsx("summary", { style: { cursor: 'pointer', fontWeight: 700, color: '#0f172a' }, children: stage }), arts.length === 0 && (_jsx("div", { style: { marginTop: 8, color: '#334155' }, children: ev?.message || 'No output yet' })), arts.length > 0 && (_jsxs("div", { style: { marginTop: 8 }, children: [_jsxs("div", { style: { fontSize: 12, color: '#475569' }, children: ["Output artifacts: ", arts.join(', ')] }), _jsxs("div", { style: { marginTop: 8, display: 'flex', gap: 8, flexWrap: 'wrap' }, children: [_jsx("button", { style: { padding: '6px 10px' }, onClick: () => loadStageArtifacts(stage, arts), children: "Load all outputs" }), _jsx("button", { style: { padding: '6px 10px' }, onClick: () => setStageArtifacts(prev => ({ ...prev, [stage]: [] })), children: "Clear" })] }), !loaded && _jsx("div", { style: { marginTop: 8, fontSize: 12, color: '#64748b' }, children: "Loading outputs\u2026" }), loaded && loaded.length > 0 && (_jsx("div", { style: { marginTop: 10 }, children: loaded.map((a) => (_jsxs("details", { open: true, style: { marginBottom: 10, border: '1px solid #dbeafe', borderRadius: 10, padding: 10, background: '#f8fafc' }, children: [_jsx("summary", { style: { cursor: 'pointer', fontWeight: 700, fontSize: 13 }, children: a.logical }), _jsx("pre", { style: { whiteSpace: 'pre-wrap', background: '#0b1020', color: '#d6e1ff', padding: 10, borderRadius: 8, overflow: 'auto', maxHeight: 420, marginTop: 8 }, children: a.content })] }, a.logical))) }))] }))] }, stage));
                                        })] })] }), _jsxs("div", { style: {
                                border: '1px solid #dbeafe',
                                borderRadius: 16,
                                padding: 18,
                                background: 'white',
                                boxShadow: '0 8px 22px rgba(15,23,42,0.06)',
                            }, children: [_jsx("h2", { style: { marginTop: 0, fontSize: 16 }, children: "4) Artifacts + Download" }), status === 'succeeded' ? (_jsx(_Fragment, { children: _jsx("a", { href: downloadUrl, children: _jsx("button", { style: { padding: '10px 14px' }, children: "Download ZIP" }) }) })) : (_jsx("p", { style: { color: '#666' }, children: "ZIP will be available when the run succeeds." })), _jsxs("div", { style: { marginTop: 16 }, children: [_jsx("h3", { style: { margin: '12px 0' }, children: "Artifacts" }), !artifacts && _jsx("div", { style: { color: '#777' }, children: "No artifacts loaded yet." }), artifacts && (_jsx("div", { style: { maxHeight: 260, overflow: 'auto', border: '1px solid #eee', borderRadius: 8, padding: 10 }, children: Object.keys(artifacts).sort().map((k) => (_jsxs("div", { style: { marginBottom: 8 }, children: [_jsxs("button", { onClick: () => openArtifact(k), style: { padding: '6px 10px' }, children: ["Open latest: ", k] }), _jsxs("div", { style: { fontSize: 12, color: '#666', marginTop: 4 }, children: [artifacts[k].length, " version(s)"] })] }, k))) }))] }), _jsxs("div", { style: { marginTop: 14 }, children: [!artifactView && _jsx("div", { style: { fontSize: 12, color: '#64748b' }, children: "Select an artifact to preview it here." }), artifactView && (_jsxs("div", { style: { marginTop: 10 }, children: [_jsx("div", { style: { fontWeight: 800, fontSize: 13, marginBottom: 8 }, children: artifactView.logical }), _jsx("pre", { style: { whiteSpace: 'pre-wrap', background: '#0b1020', color: '#d6e1ff', padding: 12, borderRadius: 10, overflow: 'auto', maxHeight: 420 }, children: artifactView.content })] }))] })] })] })), _jsxs("div", { style: { marginTop: 24, color: '#666', fontSize: 13 }, children: ["Backend API: ", _jsx("code", { children: API_BASE })] })] }) }));
}
