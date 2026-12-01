<script setup lang="ts">
import { computed } from 'vue'

import type { MetricTrendPoint } from '../api/client'

const props = defineProps<{ points: MetricTrendPoint[] }>()

const WIDTH = 720
const HEIGHT = 240
const PADDING = { top: 20, right: 16, bottom: 52, left: 64 }

const plotWidth = WIDTH - PADDING.left - PADDING.right
const plotHeight = HEIGHT - PADDING.top - PADDING.bottom

const maxGmv = computed(() => Math.max(...props.points.map((point) => point.gmv), 1))
const slotWidth = computed(() =>
  props.points.length > 0 ? plotWidth / props.points.length : plotWidth,
)

const bars = computed(() =>
  props.points.map((point, index) => {
    const width = Math.min(slotWidth.value * 0.58, 44)
    const barHeight = Math.max((point.gmv / maxGmv.value) * plotHeight, 2)
    const x = PADDING.left + slotWidth.value * index + (slotWidth.value - width) / 2
    const y = PADDING.top + plotHeight - barHeight
    return {
      point,
      x,
      y,
      width,
      height: barHeight,
      labelX: x + width / 2,
      label: point.period_note.length > 8 ? `${point.period_note.slice(0, 8)}…` : point.period_note,
    }
  }),
)

const ticks = computed(() =>
  [0, 0.5, 1].map((ratio) => ({
    y: PADDING.top + plotHeight * (1 - ratio),
    label: formatCompact(maxGmv.value * ratio),
  })),
)

function formatCompact(value: number): string {
  if (value >= 10000) return `¥${(value / 10000).toFixed(1)}万`
  return `¥${Math.round(value)}`
}

function formatMoney(value: number): string {
  return `¥${value.toFixed(2)}`
}
</script>

<template>
  <el-empty v-if="points.length === 0" description="还没有经营数据，去商品工作台 C 区回填后可看到走势" :image-size="80" />
  <div v-else class="chart-wrap">
    <svg :viewBox="`0 0 ${WIDTH} ${HEIGHT}`" class="chart" role="img" aria-label="经营指标走势">
      <defs>
        <linearGradient id="gmv-bar" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stop-color="#ff8a00" />
          <stop offset="100%" stop-color="#ff5000" />
        </linearGradient>
      </defs>
      <line
        v-for="tick in ticks"
        :key="tick.y"
        :x1="PADDING.left"
        :y1="tick.y"
        :x2="WIDTH - PADDING.right"
        :y2="tick.y"
        stroke="rgba(255,255,255,.08)"
        stroke-width="1"
      />
      <text
        v-for="tick in ticks"
        :key="`label-${tick.y}`"
        :x="PADDING.left - 8"
        :y="tick.y + 4"
        text-anchor="end"
        font-size="11"
        fill="#909399"
      >
        {{ tick.label }}
      </text>

      <g v-for="bar in bars" :key="bar.point.id">
        <rect
          :x="bar.x"
          :y="bar.y"
          :width="bar.width"
          :height="bar.height"
          rx="4"
          fill="url(#gmv-bar)"
          fill-opacity="0.95"
        >
          <title>
            {{ bar.point.product_name }} · {{ bar.point.period_note }}｜GMV
            {{ formatMoney(bar.point.gmv) }}｜CTR {{ bar.point.ctr.toFixed(2) }}%｜CVR
            {{ bar.point.cvr.toFixed(2) }}%
          </title>
        </rect>
        <text
          :x="bar.labelX"
          :y="PADDING.top + plotHeight + 16"
          text-anchor="middle"
          font-size="10"
          fill="#606266"
        >
          {{ bar.label }}
        </text>
        <text
          :x="bar.labelX"
          :y="PADDING.top + plotHeight + 32"
          text-anchor="middle"
          font-size="10"
          fill="#a8abb2"
        >
          {{ formatCompact(bar.point.gmv) }}
        </text>
      </g>
    </svg>
    <el-text type="info" size="small">
      柱高为各商品该周期 GMV（最近 {{ points.length }} 条已回填记录，按录入顺序排列）
    </el-text>
  </div>
</template>

<style scoped>
.chart-wrap {
  width: 100%;
}

.chart {
  width: 100%;
  height: 240px;
}
</style>
