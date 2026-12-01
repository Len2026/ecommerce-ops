<script setup lang="ts">
import { computed } from 'vue'

export interface MetricTotals {
  gmv: number
  impressions: number
  clicks: number
  conversions: number
  roi: number
}

const props = defineProps<{ totals: MetricTotals | null; loading?: boolean }>()

function formatInt(value: number): string {
  return Math.round(value).toLocaleString('zh-CN')
}

function formatMoney(value: number): string {
  return `¥${Math.round(value).toLocaleString('zh-CN')}`
}

const items = computed(() => {
  const totals = props.totals
  return [
    {
      key: 'gmv',
      label: 'GMV',
      value: totals ? formatMoney(totals.gmv) : '—',
      hint: '已回填周期合计',
      icon: 'M4 19V5m0 14h16M8 15l3-4 3 2 4-6',
      accent: 'linear-gradient(135deg, #ff5000, #ff8a00)',
    },
    {
      key: 'impressions',
      label: '曝光',
      value: totals ? formatInt(totals.impressions) : '—',
      hint: '周期曝光合计',
      icon: 'M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12Zm10 2.5a2.5 2.5 0 1 0 0-5 2.5 2.5 0 0 0 0 5Z',
      accent: 'linear-gradient(135deg, #3b82f6, #60a5fa)',
    },
    {
      key: 'clicks',
      label: '点击',
      value: totals ? formatInt(totals.clicks) : '—',
      hint: '周期点击合计',
      icon: 'm4 4 7 16 2-6 6-2L4 4Z',
      accent: 'linear-gradient(135deg, #7c3aed, #a855f7)',
    },
    {
      key: 'conversions',
      label: '转化',
      value: totals ? formatInt(totals.conversions) : '—',
      hint: '周期成交件数',
      icon: 'M9 12l2 2 4-4m6 2a9 9 0 1 1-18 0 9 9 0 0 1 18 0Z',
      accent: 'linear-gradient(135deg, #00c48c, #34d399)',
    },
    {
      key: 'roi',
      label: '平均 ROI',
      value: totals ? totals.roi.toFixed(2) : '—',
      hint: '各周期 ROI 均值',
      icon: 'M4 18 9 8l4 5 3-4 4 6',
      accent: 'linear-gradient(135deg, #ff8a00, #ffb347)',
    },
  ]
})
</script>

<template>
  <div v-loading="loading" class="cockpit-grid">
    <div v-for="item in items" :key="item.key" class="cockpit-card">
      <div class="metric-icon" :style="{ background: item.accent }">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8">
          <path :d="item.icon" stroke-linecap="round" stroke-linejoin="round" />
        </svg>
      </div>
      <div class="metric-body">
        <span class="metric-label">{{ item.label }}</span>
        <span class="metric-value">{{ item.value }}</span>
        <span class="metric-hint">{{ item.hint }}</span>
      </div>
      <span class="metric-glow" :style="{ background: item.accent }" />
    </div>
  </div>
</template>

<style scoped>
.cockpit-grid {
  display: grid;
  grid-template-columns: repeat(5, minmax(0, 1fr));
  gap: 14px;
}

.cockpit-card {
  position: relative;
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 16px 18px;
  border-radius: var(--cockpit-radius);
  border: 1px solid var(--cockpit-line);
  background: linear-gradient(160deg, rgba(255, 255, 255, 0.035), rgba(255, 255, 255, 0.008)),
    var(--cockpit-panel);
  box-shadow: var(--cockpit-shadow);
  overflow: hidden;
}

.cockpit-card::after {
  content: '';
  position: absolute;
  inset: auto -30% -60% auto;
  width: 140px;
  height: 140px;
  border-radius: 50%;
  filter: blur(30px);
  opacity: 0.16;
  background: var(--cockpit-primary);
}

.metric-icon {
  flex: 0 0 auto;
  width: 44px;
  height: 44px;
  border-radius: 12px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: #fff;
  box-shadow: 0 8px 18px rgba(0, 0, 0, 0.35);
}

.metric-icon svg {
  width: 22px;
  height: 22px;
}

.metric-body {
  display: flex;
  flex-direction: column;
  gap: 2px;
  min-width: 0;
}

.metric-label {
  font-size: 12px;
  color: var(--cockpit-muted);
  letter-spacing: 0.5px;
}

.metric-value {
  font-size: 30px;
  font-weight: 800;
  line-height: 1.1;
  color: var(--cockpit-text);
  letter-spacing: 0.3px;
  text-shadow: 0 0 22px rgba(255, 255, 255, 0.08);
  white-space: nowrap;
}

.metric-hint {
  font-size: 11px;
  color: var(--cockpit-muted);
}

.metric-glow {
  position: absolute;
  left: 0;
  top: 0;
  width: 3px;
  height: 100%;
  opacity: 0.9;
}

@media (max-width: 1200px) {
  .cockpit-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .cockpit-grid {
    grid-template-columns: 1fr;
  }
}
</style>
