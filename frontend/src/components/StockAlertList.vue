<script setup lang="ts">
import type { StockAlert } from '../api/client'

defineProps<{ alerts: StockAlert[]; loading?: boolean }>()

const emit = defineEmits<{ (e: 'go-product', productId: number): void }>()
</script>

<template>
  <el-table v-loading="loading" :data="alerts" stripe empty-text="暂无库存预警">
    <el-table-column prop="product_name" label="商品" min-width="150" />
    <el-table-column prop="shop_name" label="店铺" min-width="120" />
    <el-table-column prop="spec_name" label="规格" min-width="120" />
    <el-table-column label="库存" width="100">
      <template #default="{ row }">
        <el-tag type="danger" effect="dark">{{ row.stock }}</el-tag>
      </template>
    </el-table-column>
    <el-table-column prop="stock_threshold" label="预警阈值" width="100" />
    <el-table-column label="操作" width="110">
      <template #default="{ row }">
        <el-button link type="primary" size="small" @click="emit('go-product', row.product_id)">
          查看商品
        </el-button>
      </template>
    </el-table-column>
  </el-table>
</template>
