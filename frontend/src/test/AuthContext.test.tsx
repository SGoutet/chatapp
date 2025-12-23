import { render, screen, waitFor } from '@testing-library/react'
import { describe, it, expect, vi, beforeEach } from 'vitest'
import { AuthProvider, useAuth } from '../contexts/AuthContext'
import axios from 'axios'

// Provide a factory so vitest can mock axios correctly in ESM environment.
// We export a default object with the methods the app uses (get/post).
vi.mock('axios', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn()
  }
}))

describe('AuthContext', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    localStorage.clear()
  })

  it('should provide auth context', async () => {
    const TestComponent = () => {
      const { user, sessionToken } = useAuth()
      return (
        <div>
          <span data-testid="user">{user?.username || 'No user'}</span>
          <span data-testid="token">{sessionToken ? 'Has token' : 'No token'}</span>
        </div>
      )
    }

    render(
      <AuthProvider>
        <TestComponent />
      </AuthProvider>
    )

    expect(screen.getByTestId('user')).toHaveTextContent('No user')
    expect(screen.getByTestId('token')).toHaveTextContent('No token')
  })

  it('should load session from localStorage on mount', async () => {
    localStorage.setItem('session_token', 'test-token')
    const mockAxios = axios.get as any
    mockAxios.mockResolvedValue({
      data: { id: 1, username: 'testuser' }
    })

    const TestComponent = () => {
      const { user } = useAuth()
      return <div data-testid="user">{user?.username || 'No user'}</div>
    }

    render(
      <AuthProvider>
        <TestComponent />
      </AuthProvider>
    )

    await waitFor(() => {
      expect(mockAxios).toHaveBeenCalled()
    })
  })
})

