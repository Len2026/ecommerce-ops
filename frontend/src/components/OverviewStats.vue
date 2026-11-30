<script setup lang="ts">
import { computed } from 'vue'

import type { Overview } from '../api/client'

const props = defineProps<{ overview: Overview | null; loading?: boolean }>()

const items = computed(() => [
  { label: '店铺总数', value: props.overview?.shop_total ?? 0, color: '#409eff' },
  { label: '商品总数', value: props.overview?.product_total ?? 0, color: '#67c23a' },
  { label: '在售商品', value: props.overview?.on_sale_count ?? 0, color: '#e6a23c' },
  { label: '库存预警', value: props.overview?.stock_alert_count ?? 0, color: '#f56c6c' },
])
</script>

<template>
  <el-row :gutter="16" v-loading="loading">
    <el-col v-for="item in items" :key="item.label" :xs="12" :sm="12" :md="6">
      <el-card shadow="never">
        <el-statistic :title="item.label" :value="item.value" :value-style="{ color: item.color }" />
      </el-card>
    </el-col>
  </el-row>
</template>
