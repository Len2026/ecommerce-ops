/**
 * 统一请求封装。开发环境走 Vite 代理（/api -> http://127.0.0.1:8000）。
 */

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`, {
    headers: { 'Content-Type': 'application/json', ...(init?.headers ?? {}) },
    ...init,
  })
  if (!response.ok) {
    const detail = await response.text().catch(() => '')
    throw new Error(`请求失败 ${response.status} ${response.statusText} ${detail}`.trim())
  }
  return (await response.json()) as T
}

function buildQuery(params: Record<string, string | number | undefined>): string {
  const search = new URLSearchParams()
  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== '') search.set(key, String(value))
  })
  const query = search.toString()
  return query ? `?${query}` : ''
}

export interface Health {
  status: string
  app: string
  version: string
  database: string
  env: string
}

export interface Product {
  id: number
  shop_id: number
  shop_name: string | null
  name: string
  category: string
  price: number
  main_sku_note: string | null
  status: string
  created_at: string
}

export const api = {
  health: () => request<Health>('/health'),
  products: (params: { keyword?: string; shop_id?: number; status?: string } = {}) =>
    request<Product[]>(`/products${buildQuery(params)}`),
}
