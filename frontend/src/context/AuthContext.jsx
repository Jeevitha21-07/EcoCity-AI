import React, { createContext, useContext, useEffect, useState } from 'react'
import { authAPI } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try {
      const raw = localStorage.getItem('ecocity_user')
      return raw ? JSON.parse(raw) : null
    } catch {
      return null
    }
  })
  const [token, setToken] = useState(() => localStorage.getItem('ecocity_token'))
  const [loading, setLoading] = useState(Boolean(localStorage.getItem('ecocity_token')))

  useEffect(() => {
    const verify = async () => {
      const storedToken = localStorage.getItem('ecocity_token')
      if (!storedToken) {
        setLoading(false)
        return
      }
      try {
        const res = await authAPI.me()
        setUser(res.data)
        localStorage.setItem('ecocity_user', JSON.stringify(res.data))
      } catch {
        localStorage.removeItem('ecocity_token')
        localStorage.removeItem('ecocity_user')
        setToken(null)
        setUser(null)
      } finally {
        setLoading(false)
      }
    }
    verify()

    const handleUnauthorized = () => {
      setToken(null)
      setUser(null)
    }
    window.addEventListener('ecocity:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('ecocity:unauthorized', handleUnauthorized)
  }, [])

  const login = async (email, password) => {
    const res = await authAPI.login({ email, password })
    const { access_token, user: userData } = res.data
    localStorage.setItem('ecocity_token', access_token)
    localStorage.setItem('ecocity_user', JSON.stringify(userData))
    setToken(access_token)
    setUser(userData)
    return userData
  }

  const register = async (payload) => {
    const res = await authAPI.register(payload)
    const { access_token, user: userData } = res.data
    localStorage.setItem('ecocity_token', access_token)
    localStorage.setItem('ecocity_user', JSON.stringify(userData))
    setToken(access_token)
    setUser(userData)
    return userData
  }

  const logout = () => {
    localStorage.removeItem('ecocity_token')
    localStorage.removeItem('ecocity_user')
    setToken(null)
    setUser(null)
  }

  const refreshUser = async () => {
    const res = await authAPI.me()
    setUser(res.data)
    localStorage.setItem('ecocity_user', JSON.stringify(res.data))
    return res.data
  }

  const isAdmin = user?.role === 'Administrator'
  const isOfficer = user?.role === 'Waste Management Officer'
  const isManager = user?.role === 'Recycling Center Manager'

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(token && user),
        isAdmin,
        isOfficer,
        isManager,
        login,
        register,
        logout,
        refreshUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
