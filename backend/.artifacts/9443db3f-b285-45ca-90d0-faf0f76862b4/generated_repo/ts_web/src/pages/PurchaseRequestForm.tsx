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

  const firstInputRef = useRef<HTMLInputElement>(null)

  useEffect(() => {
    firstInputRef.current?.focus()
  }, [])

  const handleItemChange = (index: number, field: keyof Item, value: string | number) => {
    const newItems = [...items]
    if (field === 'quantity' || field === 'unit_price') {
      newItems[index][field] = Number(value)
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
    const newItems = items.filter((_, i) => i !== index)
    setItems(newItems)
  }

  const validateForm = () => {
    if (vendorId === '') {
      setError('Vendor must be selected.')
      return false
    }
    for (const item of items) {
      if (!item.description.trim()) {
        setError('All items must have a description.')
        return false
      }
      if (item.quantity <= 0) {
        setError('Item quantity must be greater than zero.')
        return false
      }
      if (item.unit_price < 0) {
        setError('Item unit price cannot be negative.')
        return false
      }
    }
    setError(null)
    return true
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!validateForm()) return
    setIsSubmitting(true)
    setSuccess(null)
    try {
      // Example API call - replace with real endpoint
      await axios.post('/api/purchase-requests', {
        requesterId: user?.username,
        vendorId,
        items
      })
      setSuccess('Purchase request submitted successfully.')
      setVendorId('')
      setItems([{ description: '', quantity: 1, unit_price: 0 }])
    } catch (err) {
      setError('Failed to submit purchase request. Please try again later.')
    } finally {
      setIsSubmitting(false)
    }
  }

  return (
    <main className="container" aria-label="Purchase Request Form">
      <h1 tabIndex={-1}>Create Purchase Request</h1>
      <form onSubmit={handleSubmit} noValidate aria-describedby={error ? 'form-error' : success ? 'form-success' : undefined}>
        <fieldset>
          <legend>Vendor Information</legend>
          <label htmlFor="vendor">Vendor</label>
          <select
            id="vendor"
            name="vendor"
            value={vendorId}
            onChange={e => setVendorId(e.target.value === '' ? '' : Number(e.target.value))}
            required
            aria-required="true"
          >
            <option value="">Select a vendor</option>
            {/* TODO: Replace with dynamic vendor list */}
            <option value={1}>Vendor A</option>
            <option value={2}>Vendor B</option>
          </select>
        </fieldset>

        <fieldset>
          <legend>Items</legend>
          {items.map((item, index) => (
            <div key={index} style={{ marginBottom: '1rem' }}>
              <label htmlFor={`description-${index}`}>Description</label>
              <input
                ref={index === 0 ? firstInputRef : null}
                id={`description-${index}`}
                type="text"
                value={item.description}
                onChange={e => handleItemChange(index, 'description', e.target.value)}
                required
                aria-required="true"
              />

              <label htmlFor={`quantity-${index}`}>Quantity</label>
              <input
                id={`quantity-${index}`}
                type="number"
                min={1}
                value={item.quantity}
                onChange={e => handleItemChange(index, 'quantity', e.target.value)}
                required
                aria-required="true"
              />

              <label htmlFor={`unit_price-${index}`}>Unit Price</label>
              <input
                id={`unit_price-${index}`}
                type="number"
                min={0}
                step={0.01}
                value={item.unit_price}
                onChange={e => handleItemChange(index, 'unit_price', e.target.value)}
                required
                aria-required="true"
              />

              <button
                type="button"
                onClick={() => removeItem(index)}
                aria-label={`Remove item ${index + 1}`}
                disabled={items.length === 1}
                style={{ marginTop: '0.25rem' }}
              >
                Remove Item
              </button>
            </div>
          ))}
          <button type="button" onClick={addItem} aria-label="Add new item">
            Add Item
          </button>
        </fieldset>

        {error && <p id="form-error" className="error-message" role="alert">{error}</p>}
        {success && <p id="form-success" className="success-message" role="status">{success}</p>}

        <button type="submit" disabled={isSubmitting} aria-busy={isSubmitting} aria-label="Submit purchase request form">
          {isSubmitting ? 'Submitting...' : 'Submit Purchase Request'}
        </button>
      </form>
    </main>
  )
}

export default PurchaseRequestForm
