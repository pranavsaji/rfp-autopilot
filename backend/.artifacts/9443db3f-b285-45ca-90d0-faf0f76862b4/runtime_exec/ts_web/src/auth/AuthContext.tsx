import React, { createContext, useContext, useState, ReactNode } from 'react'

export type Role = 'Procurement Officer' | 'Contract Manager' | 'Compliance Auditor' | 'Vendor'

export interface User {
  username: string
  email: string
  role: Role
  token: string
}

interface AuthContextType {
  user: User | null
  login: (username: string, password: string) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export const AuthProvider = ({ children }: { children: ReactNode }) => {
  const [user, setUser] = useState<User | null>(null)

  const login = async (username: string, password: string) => {
    // Mock login: accept any username/password
    // Assign roles based on username for demo
    let role: Role = 'Vendor'
    if (username.toLowerCase().includes('proc')) role = 'Procurement Officer'
    else if (username.toLowerCase().includes('contract')) role = 'Contract Manager'
    else if (username.toLowerCase().includes('compliance')) role = 'Compliance Auditor'

    // Mock token
    const token = `token_${username.toLowerCase().replace(/\s/g, '_')}`

    setUser({ username, email: `${username}@example.com`, role, token })
  }

  const logout = () => {
    setUser(null)
  }

  return <AuthContext.Provider value={{ user, login, logout }}>{children}</AuthContext.Provider>
}

export const useAuth = () => {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}
