import React from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

const Dashboard = () => {
  const { user, logout } = useAuth()

  return (
    <main className="container" aria-label="Dashboard">
      <header>
        <h1 tabIndex={-1}>Welcome, {user?.username}</h1>
        <p>Role: {user?.role}</p>
        <button onClick={logout} aria-label="Logout">Logout</button>
      </header>
      <section aria-label="Summary widgets" role="region" aria-live="polite">
        <h2>Summary</h2>
        <p>Purchase Requests: (mock) 5 pending approvals</p>
        <p>Alerts: No new alerts</p>
      </section>
      <nav aria-label="Quick actions">
        <ul style={{ listStyle: 'none', paddingLeft: 0, display: 'flex', gap: '1rem' }}>
          <li>
            <Link to="/purchase-request" className="button-link" aria-label="Create new purchase request">
              New Purchase Request
            </Link>
          </li>
          <li>
            <Link to="/vendors" className="button-link" aria-label="Manage vendors">
              Manage Vendors
            </Link>
          </li>
          <li>
            <Link to="/contracts" className="button-link" aria-label="Manage contracts">
              Manage Contracts
            </Link>
          </li>
        </ul>
      </nav>
    </main>
  )
}

export default Dashboard
