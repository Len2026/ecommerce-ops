export function formatMoney(value: number | null | undefined): string {
  if (value === null || value === undefined || Number.isNaN(Number(value))) return '-'
  return `¥ ${Number(value).toFixed(2)}`
}

export const PRODUCT_STATUS_TEXT: Record<string, string> = {
  on_sale: '在售',
  paused: '暂停',
}
