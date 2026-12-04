import { api } from "./api"

export interface User {
  id: string
  email: string
  full_name?: string | null
  is_active: boolean
  is_verified: boolean
  created_at: string
}

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
}

export interface LoginCredentials {
  email: string
  password: string
}

export interface RegisterData {
  email: string
  password: string
  full_name?: string
}

export const authService = {
  async register(data: RegisterData): Promise<TokenResponse> {
    const { data: res } = await api.post<TokenResponse>("/auth/register", data)
    if (res.access_token) {
      localStorage.setItem("access_token", res.access_token)
    }
    return res
  },

  async login(data: LoginCredentials): Promise<TokenResponse> {
    const { data: res } = await api.post<TokenResponse>("/auth/login", data)
    if (res.access_token) {
      localStorage.setItem("access_token", res.access_token)
    }
    return res
  },

  async refresh(): Promise<TokenResponse> {
    const { data: res } = await api.post<TokenResponse>("/auth/refresh")
    if (res.access_token) {
      localStorage.setItem("access_token", res.access_token)
    }
    return res
  },

  async logout(): Promise<void> {
    try {
      await api.post("/auth/logout")
    } finally {
      localStorage.removeItem("access_token")
    }
  },

  async getMe(): Promise<User> {
    const { data } = await api.get<User>("/users/me")
    return data
  },

  isAuthenticated(): boolean {
    return !!localStorage.getItem("access_token")
  },
}
