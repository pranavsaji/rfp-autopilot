import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuth } from '../auth/AuthContext'

const Login = () => {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const { login } = useAuth()
  const navigate = useNavigate()

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    try {
      await login(username, password)
      navigate('/')
    } catch {
      setError('Login failed')
    }
  }

  return (
    <main className="login-container" aria-label="Login form">
      <h1>Enterprise Procurement Management System</h1>
      <form onSubmit={handleSubmit} aria-describedby="login-instructions">
        <p id="login-instructions">Enter your username and password to log in.</p>
        <label htmlFor="username">Username</label>
        <input
          id="username"
          name="username"
          type="text"
          required
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          aria-required="true"
        />

        <label htmlFor="password">Password</label>
        <input
          id="password"
          name="password"
          type="password"
          required
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          aria-required="true"
        />

        <button type="submit">Log In</button>
        {error && <p role="alert" style={{ color: 'red' }}>{error}</p>}
      </form>
    </main>
  )
}

export default Login
