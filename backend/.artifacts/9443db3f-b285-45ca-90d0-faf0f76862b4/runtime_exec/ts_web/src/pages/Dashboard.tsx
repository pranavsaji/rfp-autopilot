import React from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

const Dashboard = () => {
  const { user, logout } = useAuth()

  return (
    <main aria-label="Dashboard">
      <header>
        <h1>Welcome, {user?.username}</h1>
        <p>Role: {user?.role}</p>
        <button onClick={logout}>Logout</button>
      </header>
      <section aria-label="Summary widgets">
        <div role="region" aria-live="polite">
          <h2>Summary</h2>
          <p>Purchase Requests: (mock) 5 pending approvals</p>
          <p>Alerts: No new alerts</p>
        </div>
      </section>
      <nav aria-label="Quick actions">
        <ul>
          {user?.role === 'Procurement Officer' && (
            <li>
              <Link to="/purchase-request">Create Purchase Request</Link>
            </li>
          )}
          {/* Additional quick actions can be added here */}
        </ul>
      </nav>
    </main>
  )
}

export default Dashboard
