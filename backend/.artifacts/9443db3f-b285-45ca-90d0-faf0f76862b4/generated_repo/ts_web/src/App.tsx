import React from 'react'
import { Routes, Route, Navigate } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import PurchaseRequestForm from './pages/PurchaseRequestForm'
import Login from './pages/Login'
import { AuthProvider, useAuth } from './auth/AuthContext'

const PrivateRoute = ({ children }: { children: JSX.Element }) => {
  const { user } = useAuth()
  if (!user) {
    return <Navigate to="/login" replace />
  }
  return children
}

const App = () => {
  return (
    <AuthProvider>
      <Routes>
        <Route path="/login" element={<Login />} />
        <Route
          path="/"
          element={
            <PrivateRoute>
              <Dashboard />
            </PrivateRoute>
          }
        />
        <Route
          path="/purchase-request"
          element={
            <PrivateRoute>
              <PurchaseRequestForm />
            </PrivateRoute>
          }
        />
      </Routes>
    </AuthProvider>
  )
}

export default App
