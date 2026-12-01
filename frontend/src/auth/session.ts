export type Role = 'operator' | 'admin'

export interface AuthUser {
  id: number
  username: string
  display_name: string
  role: Role
}

const TOKEN_KEY = 'ecommerce-ops-token'
const USER_KEY = 'ecommerce-ops-user'

function safeGet(key: string): string {
  try {
    return localStorage.getItem(key) ?? ''
  } catch {
    return ''
  }
}

export function getToken(): string {
  return safeGet(TOKEN_KEY)
}

export function getUser(): AuthUser | null {
  const raw = safeGet(USER_KEY)
  if (!raw) return null
  try {
    const parsed = JSON.parse(raw) as AuthUser
    if (!parsed || typeof parsed.username !== 'string') return null
    return parsed
  } catch {
    return null
  }
}

export function setSession(token: string, user: AuthUser): void {
  try {
    localStorage.setItem(TOKEN_KEY, token)
    localStorage.setItem(USER_KEY, JSON.stringify(user))
  } catch {
    /* 隐私模式下忽略 */
  }
}

export function clearSession(): void {
  try {
    localStorage.removeItem(TOKEN_KEY)
    localStorage.removeItem(USER_KEY)
  } catch {
    /* 忽略 */
  }
}
