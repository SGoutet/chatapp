import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react'
import axios from 'axios'

interface User {
  id: number
  username: string
  profile_picture?: string
}

interface AuthContextType {
  user: User | null
  setUser: (user: User) => void
  sessionToken: string | null
  login: (username: string, password: string) => Promise<void>
  register: (username: string, password: string) => Promise<void>
  logout: () => Promise<void>
  resetPassword: (oldPassword: string, newPassword: string) => Promise<void>
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export const useAuth = () => {
  const context = useContext(AuthContext)
  if (!context) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return context
}

export const AuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null)
  const [sessionToken, setSessionToken] = useState<string | null>(null)

  useEffect(() => {
    // Check for stored session on mount
    const storedToken = localStorage.getItem('session_token')
    if (storedToken) {
      setSessionToken(storedToken)
      fetchCurrentUser(storedToken)
    }
  }, [])

  const fetchCurrentUser = async (token: string) => {
    try {
      const response = await axios.get('/api/users/me', {
        headers: { session_token: token },
      })
      setUser(response.data)
    } catch (error) {
      console.error('Failed to fetch current user:', error)
      localStorage.removeItem('session_token')
      setSessionToken(null)
    }
  }

  const login = async (username: string, password: string) => {
    const response = await axios.post('/api/auth/login', { username, password })
    const token = response.data.session_token
    setSessionToken(token)
    localStorage.setItem('session_token', token)
    await fetchCurrentUser(token)
  }

  const register = async (username: string, password: string) => {
    await axios.post('/api/auth/register', { username, password })
    // After registration, automatically log in
    await login(username, password)
  }

  const logout = async () => {
    if (sessionToken) {
      try {
        await axios.post('/api/auth/logout', null, {
          headers: { session_token: sessionToken },
        })
      } catch (error) {
        console.error('Logout error:', error)
      }
    }
    setSessionToken(null)
    setUser(null)
    localStorage.removeItem('session_token')
  }

  const resetPassword = async (oldPassword: string, newPassword: string) => {
    if (!user || !sessionToken) throw new Error('Not authenticated')
    
    await axios.post('/api/auth/reset-password', {
      old_password: oldPassword,
      new_password: newPassword,
    }, {
      headers: { session_token: sessionToken },
    })
  }

  return (
    <AuthContext.Provider value={{ user, setUser, sessionToken, login, register, logout, resetPassword }}>
      {children}
    </AuthContext.Provider>
  )
}
