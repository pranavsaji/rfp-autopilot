import React, { useState, useEffect, useRef } from 'react'
import axios from 'axios'
import { useAuth } from '../auth/AuthContext'

interface Item {
  description: string
  quantity: number
  unit_price: number
}

const PurchaseRequestForm = () => {
  const { user } = useAuth()
  const [vendorId, setVendorId] = useState<number | ''>('')
  const [items, setItems] = useState<Item[]>([
    { description: '', quantity: 1, unit_price: 0 }
  ])
  const [error, setError] = useState<string | null>(null)
  const [success, setSuccess] = useState<string | null>(null)
  const [isSubmitting, setIsSubmitting] = useState(false)

  // Autosave draft to localStorage
  const formRef = useRef<HTMLFormElement>(null)

  useEffect(() => {
    const draft = localStorage.getItem('purchaseRequestDraft')
    if (draft) {
      try {
        const parsed = JSON.parse(draft)
        if (parsed.vendorId) setVendorId(parsed.vendorId)
        if (parsed.items) setItems(parsed.items)
      } catch {}
    }
  }, [])

  useEffect(() => {
    const draft = { vendorId, items }
    localStorage.setItem('purchaseRequestDraft', JSON.stringify(draft))
  }, [vendorId, items])

  const handleItemChange = (index: number, field: keyof Item, value: string | number) => {
    const newItems = [...items]
    if (field === 'quantity' || field === 'unit_price') {
      const num = Number(value)
      if (isNaN(num) || num < 0) return
      newItems[index][field] = num
    } else {
      newItems[index][field] = value as string
    }
    setItems(newItems)
  }

  const addItem = () => {
    setItems([...items, { description: '', quantity: 1, unit_price: 0 }])
  }

  const removeItem = (index: number) => {
    if (items.length === 1) return
    setItems(items.filter((_, i) => i !== index))
  }

  const validate = () => {
    if (!vendorId) {
      setError('Vendor ID is required')
      return false
    }
    for (const item of items) {
      if (!item.description.trim()) {
        setError('All item descriptions are required')
        return false
      }
      if (item.quantity <= 0) {
        setError('Item quantities must be greater than zero')
        return false
      }
      if (item.unit_price <= 0) {
        setError('Item unit prices must be greater than zero')
        return false
      }
    }
    setError(null)
    return true
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!validate()) return
    setIsSubmitting(true)
    try {
      const token = user?.token
      if (!token) throw new Error('Not authenticated')
      const response = await axios.post(
        '/api/purchase-requests',
        { vendor_id: vendorId, items },
        { headers: { Authorization: `Bearer ${token}` } }
      )
      setSuccess('Purchase request submitted successfully')
      localStorage.removeItem('purchaseRequestDraft')
      setVendorId('')
      setItems([{ description: '', quantity: 1, unit_price: 0 }])
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Submission failed')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <main aria-label="Purchase Request Form">
      <h1>Create Purchase Request</h1>
      <form onSubmit={handleSubmit} ref={formRef} aria-describedby="form-instructions">
        <p id="form-instructions">Fill in the form and submit your purchase request. Use keyboard to navigate.</p>

        <label htmlFor="vendorId">Vendor ID</label>
        <input
          id="vendorId"
          name="vendorId"
          type="number"
          value={vendorId}
          onChange={(e) => setVendorId(Number(e.target.value))}
          required
          aria-required="true"
        />

        <fieldset>
          <legend>Items</legend>
          {items.map((item, idx) => (
            <div key={idx} style={{ marginBottom: '1rem' }}>
              <label htmlFor={`desc-${idx}`}>Description</label>
              <input
                id={`desc-${idx}`}
                type="text"
                value={item.description}
                onChange={(e) => handleItemChange(idx, 'description', e.target.value)}
                required
                aria-required="true"
              />

              <label htmlFor={`qty-${idx}`}>Quantity</label>
              <input
                id={`qty-${idx}`}
                type="number"
                min={1}
                value={item.quantity}
                onChange={(e) => handleItemChange(idx, 'quantity', e.target.value)}
                required
                aria-required="true"
              />

              <label htmlFor={`price-${idx}`}>Unit Price</label>
              <input
                id={`price-${idx}`}
                type="number"
                min={0.01}
                step={0.01}
                value={item.unit_price}
                onChange={(e) => handleItemChange(idx, 'unit_price', e.target.value)}
                required
                aria-required="true"
              />

              <button type="button" onClick={() => removeItem(idx)} aria-label={`Remove item ${idx + 1}`}>
                Remove
              </button>
            </div>
          ))}
          <button type="button" onClick={addItem} aria-label="Add new item">
            Add Item
          </button>
        </fieldset>

        <button type="submit" disabled={isSubmitting} aria-busy={isSubmitting}>
          Submit Purchase Request
        </button>

        {error && <p role="alert" style={{ color: 'red' }}>{error}</p>}
        {success && <p role="status" style={{ color: 'green' }}>{success}</p>}
      </form>
    </main>
  )
}

export default PurchaseRequestForm
