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
      setError('Login failed. Please check your credentials and try again.')
    }
  }

  return (
    <main className="container" aria-label="Login page">
      <h1 tabIndex={-1}>Login</h1>
      <form onSubmit={handleSubmit} aria-describedby={error ? 'login-error' : undefined} noValidate>
        <label htmlFor="username">Username</label>
        <input
          id="username"
          name="username"
          type="text"
          value={username}
          onChange={e => setUsername(e.target.value)}
          required
          autoComplete="username"
          aria-required="true"
        />

        <label htmlFor="password">Password</label>
        <input
          id="password"
          name="password"
          type="password"
          value={password}
          onChange={e => setPassword(e.target.value)}
          required
          autoComplete="current-password"
          aria-required="true"
        />

        {error && <p id="login-error" className="error-message" role="alert">{error}</p>}

        <button type="submit" aria-label="Submit login form">Login</button>
      </form>
    </main>
  )
}

export default Login
