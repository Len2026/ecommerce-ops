/**
 * 统一请求封装。开发环境走 Vite 代理（/api -> http://127.0.0.1:8000）。
 */

import { clearSession, getToken, type AuthUser } from '../auth/session'

const BASE_URL = import.meta.env.VITE_API_BASE_URL ?? '/api'

type QueryValue = string | number | boolean | undefined

interface RequestOptions {
  method?: 'GET' | 'POST' | 'PUT' | 'PATCH' | 'DELETE'
  body?: unknown
  query?: Record<string, QueryValue>
}

function buildQuery(query: Record<string, QueryValue>): string {
  const search = new URLSearchParams()
  Object.entries(query).forEach(([key, value]) => {
    if (value !== undefined && value !== '') search.set(key, String(value))
  })
  const text = search.toString()
  return text ? `?${text}` : ''
}

function authHeaders(withJson: boolean): Record<string, string> {
  const headers: Record<string, string> = {}
  if (withJson) headers['Content-Type'] = 'application/json'
  const token = getToken()
  if (token) headers.Authorization = `Bearer ${token}`
  return headers
}

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const { method = 'GET', body, query } = options
  const response = await fetch(`${BASE_URL}${path}${buildQuery(query ?? {})}`, {
    method,
    headers: authHeaders(body !== undefined),
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  return handleResponse<T>(response, path)
}

async function requestForm<T>(path: string, form: FormData): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`, {
    method: 'POST',
    headers: authHeaders(false),
    body: form,
  })
  return handleResponse<T>(response, path)
}

async function handleResponse<T>(response: Response, path: string): Promise<T> {
  if (!response.ok) {
    if (response.status === 401 && path !== '/auth/login') {
      clearSession()
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }
    let message = `请求失败（${response.status}）`
    try {
      const data = (await response.json()) as { detail?: unknown }
      if (typeof data.detail === 'string') {
        message = data.detail
      } else if (data.detail) {
        message = JSON.stringify(data.detail)
      }
    } catch {
      /* 响应体不是 JSON，保留默认提示 */
    }
    throw new Error(message)
  }

  if (response.status === 204) return undefined as T
  return (await response.json()) as T
}

// ---------- 类型 ----------
export interface Health {
  status: string
  app: string
  version: string
  database: string
  env: string
}

export interface Shop {
  id: number
  name: string
  platform: string
  product_count: number
  created_at: string
}

export interface ShopPayload {
  name: string
  platform: string
}

export interface Product {
  id: number
  shop_id: number
  shop_name: string | null
  name: string
  category: string
  price: number
  main_sku_note: string | null
  status: 'on_sale' | 'paused'
  created_at: string
}

export interface ProductPayload {
  shop_id: number
  name: string
  category: string
  price: number
  main_sku_note: string | null
  status: 'on_sale' | 'paused'
}

export interface PlatformMapping {
  id: number
  sku_id: number
  platform: string
  platform_spec_name: string
  created_at: string
}

export interface PlatformMappingPayload {
  platform: string
  platform_spec_name: string
}

export type StockMovementReason = 'create' | 'manual' | 'import' | 'adjust'

export interface StockMovement {
  id: number
  sku_id: number
  delta: number
  stock_before: number
  stock_after: number
  reason: StockMovementReason
  operator: string
  created_at: string
}

export interface Sku {
  id: number
  product_id: number
  spec_name: string
  stock: number
  stock_threshold: number
  price: number
  is_low_stock: boolean
  platform_mappings: PlatformMapping[]
}

export interface SkuPayload {
  spec_name: string
  stock: number
  stock_threshold: number
  price: number
}

export interface Competitor {
  id: number
  product_id: number
  name: string
  price: number
  selling_points: string | null
  notes: string | null
}

export interface CompetitorPayload {
  name: string
  price: number
  selling_points: string | null
  notes: string | null
}

export interface ProductDetail extends Product {
  skus: Sku[]
  competitors: Competitor[]
}

export type DiagnosisStatus = 'draft' | 'confirmed' | 'archived'

export interface SellingPointItem {
  selling_point: string
  evidence: string
  vs_competitor: string
}

export interface Diagnosis {
  id: number
  product_id: number
  audience: string
  price_band_analysis: string
  selling_point_matrix: SellingPointItem[]
  conversion_blockers: string[]
  optimization_directions: string[]
  source_action_items: string[] | null
  status: DiagnosisStatus
  created_at: string
  updated_at: string
}

export interface DiagnosisPayload {
  audience: string
  price_band_analysis: string
  selling_point_matrix: SellingPointItem[]
  conversion_blockers: string[]
  optimization_directions: string[]
}

export interface ImagePlanContent {
  layout: string
  headline: string
  selling_point: string
  visual_suggestion: string
}

export interface VideoShot {
  scene: string
  line: string
}

export interface VideoScriptContent {
  hook: string
  shots: VideoShot[]
  cta: string
}

export type CreativePlanType = 'image' | 'video_script'
export type CreativePlanStatus = 'draft' | 'confirmed' | 'archived'

export interface CreativePlan {
  id: number
  product_id: number
  diagnosis_id: number | null
  type: CreativePlanType
  title: string
  content: ImagePlanContent | VideoScriptContent
  status: CreativePlanStatus
  created_at: string
  updated_at: string
}

export interface CreativePlanPayload {
  title?: string
  content?: ImagePlanContent | VideoScriptContent
}

export type AssetTaskType = 'image' | 'video_script'
export type AssetTaskStatus =
  | 'pending'
  | 'running'
  | 'succeeded'
  | 'failed'
  | 'timeout'
  | 'cancelled'
export type ReviewStatus = 'pending' | 'approved' | 'rejected'

export interface AssetTask {
  id: number
  product_id: number
  plan_id: number | null
  type: AssetTaskType
  status: AssetTaskStatus
  progress: number
  result_url: string | null
  error: string | null
  retry_count: number
  created_at: string
  updated_at: string
}

export interface AssetTaskPayload {
  type: AssetTaskType
  plan_id?: number | null
  force_fail?: boolean
  force_timeout?: boolean
}

export interface Asset {
  id: number
  product_id: number
  task_id: number
  url: string
  tags: string[]
  review_status: ReviewStatus
  is_archived: boolean
  created_at: string
}

export interface AssetUpdatePayload {
  tags?: string[]
  review_status?: ReviewStatus
  is_archived?: boolean
}

export type AdDecision = 'pending' | 'approved' | 'rejected'

export interface MaterialComboItem {
  asset_id: number
  url: string
  role: string
}

export interface AdPlan {
  id: number
  product_id: number
  audience: string
  bid_strategy: string
  budget_note: string
  material_combo: MaterialComboItem[]
  decision: AdDecision
  reviewer: string | null
  reviewed_at: string | null
  remark: string | null
  created_at: string
}

export interface AdPlanDecisionPayload {
  decision: 'approved' | 'rejected'
  remark?: string | null
}

export interface LoginPayload {
  username: string
  password: string
}

export interface LoginResult {
  access_token: string
  token_type: string
  user: AuthUser
}

export interface MetricRecord {
  id: number
  product_id: number
  period_note: string
  gmv: number
  impressions: number
  clicks: number
  conversions: number
  ctr: number
  cvr: number
  roi: number
  target_gmv: number
  target_ctr: number
  target_cvr: number
  created_at: string
}

export interface MetricRecordPayload {
  period_note: string
  gmv: number
  impressions: number
  clicks: number
  conversions: number
  roi: number
  target_gmv: number
  target_ctr: number
  target_cvr: number
}

export interface ComparisonRow {
  metric: string
  target: string
  actual: string
  diff: string
  status: string
}

export interface ReviewReportContent {
  generated_at?: string
  overview: {
    product_name: string
    category: string
    price: string
    main_sku: string
    competitor_summary: string
  }
  diagnosis_summary: {
    diagnosis_id: number | null
    audience: string
    selling_points: string[]
    blockers: string[]
    price_competitiveness: string
  }
  assets_summary: {
    image_plans: { id: number; title: string }[]
    video_scripts: { id: number; title: string }[]
    approved_assets: { asset_id: number; url: string; tags: string[] }[]
    note?: string
  }
  ad_experiment: {
    approved_count: number
    rejected_count: number
    records: {
      id: number
      decision: string
      reviewer: string | null
      reviewed_at: string | null
      remark: string | null
      budget_note: string
    }[]
  }
  performance_review: {
    period_note: string
    metrics: {
      gmv: number
      impressions: number
      clicks: number
      conversions: number
      ctr: number
      cvr: number
      roi: number
    }
    targets: { target_gmv: number; target_ctr: number; target_cvr: number }
    comparison: ComparisonRow[]
    attribution: string
    action_items: string[]
  }
}

export interface ReviewReport {
  id: number
  product_id: number
  content: ReviewReportContent
  created_at: string
}

export type ImportType = 'product' | 'sku' | 'metric'

export interface ImportRow {
  row: number
  valid: boolean
  errors: string[]
  values: Record<string, string>
}

export interface ImportPreview {
  type: string
  total: number
  valid_count: number
  error_count: number
  rows: ImportRow[]
}

export interface ImportCommitResult {
  created: number
  skipped: number
  errors: { row: number; reasons: string[] }[]
}

export interface ProviderSettings {
  name: string
  base_url: string
  model: string
  timeout: number
  retry: number
}

export interface QueueSettings {
  concurrency: number
  timeout_seconds: number
  max_retry: number
}

export interface AppSettings {
  llm: ProviderSettings
  image: ProviderSettings
  video: ProviderSettings
  queue: QueueSettings
}

export interface PlatformCredential {
  id: number
  shop_id: number
  shop_name: string
  platform: string
  auth_label_masked: string
  masked_status: string
  created_at: string
}

export interface PlatformCredentialPayload {
  shop_id: number
  auth_label: string
  masked_status: '未接入' | '已接入（脱敏）'
}

export interface MetricTrendPoint {
  id: number
  product_id: number
  product_name: string
  period_note: string
  gmv: number
  ctr: number
  cvr: number
  created_at: string
}

export interface Overview {
  shop_total: number
  product_total: number
  on_sale_count: number
  stock_alert_count: number
}

export interface StockAlert {
  sku_id: number
  product_id: number
  product_name: string
  shop_name: string | null
  spec_name: string
  stock: number
  stock_threshold: number
}

// ---------- 接口 ----------
export const api = {
  auth: {
    login: (payload: LoginPayload) =>
      request<LoginResult>('/auth/login', { method: 'POST', body: payload }),
    me: () => request<AuthUser>('/auth/me'),
  },

  health: () => request<Health>('/health'),

  overview: () => request<Overview>('/dashboard/overview'),
  stockAlerts: () => request<StockAlert[]>('/dashboard/stock-alerts'),

  shops: {
    list: () => request<Shop[]>('/shops'),
    create: (payload: ShopPayload) => request<Shop>('/shops', { method: 'POST', body: payload }),
    update: (id: number, payload: Partial<ShopPayload>) =>
      request<Shop>(`/shops/${id}`, { method: 'PUT', body: payload }),
    remove: (id: number) => request<{ ok: boolean }>(`/shops/${id}`, { method: 'DELETE' }),
  },

  products: {
    list: (params: { shop_id?: number; keyword?: string; status?: string } = {}) =>
      request<Product[]>('/products', { query: params }),
    detail: (id: number) => request<ProductDetail>(`/products/${id}`),
    create: (payload: ProductPayload) =>
      request<Product>('/products', { method: 'POST', body: payload }),
    update: (id: number, payload: Partial<ProductPayload>) =>
      request<Product>(`/products/${id}`, { method: 'PUT', body: payload }),
    remove: (id: number) => request<{ ok: boolean }>(`/products/${id}`, { method: 'DELETE' }),
  },

  skus: {
    list: (productId: number) => request<Sku[]>(`/products/${productId}/skus`),
    create: (productId: number, payload: SkuPayload) =>
      request<Sku>(`/products/${productId}/skus`, { method: 'POST', body: payload }),
    update: (id: number, payload: Partial<SkuPayload>) =>
      request<Sku>(`/skus/${id}`, { method: 'PUT', body: payload }),
    remove: (id: number) => request<{ ok: boolean }>(`/skus/${id}`, { method: 'DELETE' }),
  },

  diagnoses: {
    list: (productId: number) => request<Diagnosis[]>(`/products/${productId}/diagnoses`),
    generate: (productId: number) =>
      request<Diagnosis>(`/products/${productId}/diagnoses/generate`, { method: 'POST' }),
    update: (id: number, payload: Partial<DiagnosisPayload>) =>
      request<Diagnosis>(`/diagnoses/${id}`, { method: 'PUT', body: payload }),
    confirm: (id: number) => request<Diagnosis>(`/diagnoses/${id}/confirm`, { method: 'POST' }),
    archive: (id: number) => request<Diagnosis>(`/diagnoses/${id}/archive`, { method: 'POST' }),
  },

  creativePlans: {
    list: (productId: number, type?: CreativePlanType) =>
      request<CreativePlan[]>(`/products/${productId}/creative-plans`, { query: { type } }),
    generate: (productId: number, type: CreativePlanType) =>
      request<CreativePlan[]>(`/products/${productId}/creative-plans/generate`, {
        method: 'POST',
        body: { type },
      }),
    update: (id: number, payload: CreativePlanPayload) =>
      request<CreativePlan>(`/creative-plans/${id}`, { method: 'PUT', body: payload }),
    confirm: (id: number) =>
      request<CreativePlan>(`/creative-plans/${id}/confirm`, { method: 'POST' }),
    archive: (id: number) =>
      request<CreativePlan>(`/creative-plans/${id}/archive`, { method: 'POST' }),
  },

  assetTasks: {
    list: (productId: number) => request<AssetTask[]>(`/products/${productId}/asset-tasks`),
    create: (productId: number, payload: AssetTaskPayload) =>
      request<AssetTask>(`/products/${productId}/asset-tasks`, { method: 'POST', body: payload }),
    detail: (id: number) => request<AssetTask>(`/asset-tasks/${id}`),
    cancel: (id: number) => request<AssetTask>(`/asset-tasks/${id}/cancel`, { method: 'POST' }),
    retry: (id: number) => request<AssetTask>(`/asset-tasks/${id}/retry`, { method: 'POST' }),
  },

  assets: {
    list: (productId: number, params: { review_status?: ReviewStatus; archived?: boolean } = {}) =>
      request<Asset[]>(`/products/${productId}/assets`, { query: params }),
    update: (id: number, payload: AssetUpdatePayload) =>
      request<Asset>(`/assets/${id}`, { method: 'PATCH', body: payload }),
  },

  adPlans: {
    list: (productId: number) => request<AdPlan[]>(`/products/${productId}/ad-plans`),
    generate: (productId: number) =>
      request<AdPlan>(`/products/${productId}/ad-plans/generate`, { method: 'POST' }),
    decide: (id: number, payload: AdPlanDecisionPayload) =>
      request<AdPlan>(`/ad-plans/${id}/decision`, { method: 'POST', body: payload }),
  },

  metrics: {
    list: (productId: number) => request<MetricRecord[]>(`/products/${productId}/metrics`),
    create: (productId: number, payload: MetricRecordPayload) =>
      request<MetricRecord>(`/products/${productId}/metrics`, { method: 'POST', body: payload }),
    update: (id: number, payload: Partial<MetricRecordPayload>) =>
      request<MetricRecord>(`/metrics/${id}`, { method: 'PUT', body: payload }),
    remove: (id: number) => request<{ ok: boolean }>(`/metrics/${id}`, { method: 'DELETE' }),
  },

  reviewReports: {
    list: (productId: number) =>
      request<ReviewReport[]>(`/products/${productId}/review-reports`),
    generate: (productId: number) =>
      request<ReviewReport>(`/products/${productId}/review-reports/generate`, { method: 'POST' }),
    detail: (id: number) => request<ReviewReport>(`/review-reports/${id}`),
    toDiagnosis: (id: number) =>
      request<Diagnosis>(`/review-reports/${id}/to-diagnosis`, { method: 'POST' }),
  },

  dashboardTrends: (limit = 12) =>
    request<MetricTrendPoint[]>('/dashboard/metric-trends', { query: { limit } }),

  imports: {
    templateUrl: (type: ImportType) => `${BASE_URL}/imports/templates/${type}.csv`,
    preview: (type: ImportType, file: File) => {
      const form = new FormData()
      form.append('file', file)
      return requestForm<ImportPreview>(`/imports/${type}/preview`, form)
    },
    commit: (type: ImportType, file: File) => {
      const form = new FormData()
      form.append('file', file)
      return requestForm<ImportCommitResult>(`/imports/${type}/commit`, form)
    },
  },

  settings: {
    get: () => request<AppSettings>('/settings'),
    save: (payload: AppSettings) =>
      request<AppSettings>('/settings', { method: 'PUT', body: payload }),
    platforms: () => request<PlatformCredential[]>('/settings/platforms'),
    savePlatform: (payload: PlatformCredentialPayload) =>
      request<PlatformCredential>('/settings/platforms', { method: 'POST', body: payload }),
  },

  stockMovements: {
    list: (skuId: number) => request<StockMovement[]>(`/skus/${skuId}/movements`),
  },

  platformMappings: {
    list: (skuId: number) => request<PlatformMapping[]>(`/skus/${skuId}/mappings`),
    create: (skuId: number, payload: PlatformMappingPayload) =>
      request<PlatformMapping>(`/skus/${skuId}/mappings`, { method: 'POST', body: payload }),
    remove: (id: number) =>
      request<{ ok: boolean }>(`/platform-mappings/${id}`, { method: 'DELETE' }),
  },

  competitors: {
    list: (productId: number) => request<Competitor[]>(`/products/${productId}/competitors`),
    create: (productId: number, payload: CompetitorPayload) =>
      request<Competitor>(`/products/${productId}/competitors`, { method: 'POST', body: payload }),
    update: (id: number, payload: Partial<CompetitorPayload>) =>
      request<Competitor>(`/competitors/${id}`, { method: 'PUT', body: payload }),
    remove: (id: number) => request<{ ok: boolean }>(`/competitors/${id}`, { method: 'DELETE' }),
  },
}
