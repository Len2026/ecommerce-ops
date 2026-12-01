<script setup lang="ts">
import type { ProductDetail } from '../api/client'
import { formatMoney, PRODUCT_STATUS_TEXT } from '../utils/format'

defineProps<{ product: ProductDetail }>()
const emit = defineEmits<{ (e: 'edit'): void }>()
</script>

<template>
  <div>
    <div class="panel-toolbar">
      <el-text type="info" size="small">商品主数据，改动会影响大盘展示</el-text>
      <el-button size="small" @click="emit('edit')">编辑商品</el-button>
    </div>
    <el-descriptions :column="3" border>
      <el-descriptions-item label="商品名称">{{ product.name }}</el-descriptions-item>
      <el-descriptions-item label="所属店铺">{{ product.shop_name ?? '-' }}</el-descriptions-item>
      <el-descriptions-item label="品类">{{ product.category }}</el-descriptions-item>
      <el-descriptions-item label="售价">
        <span class="price-text">{{ formatMoney(product.price) }}</span>
      </el-descriptions-item>
      <el-descriptions-item label="状态">
        <span
          class="status-pill"
          :class="product.status === 'on_sale' ? 'is-live' : 'is-paused'"
        >
          <i class="status-dot" />
          {{ PRODUCT_STATUS_TEXT[product.status] ?? product.status }}
        </span>
      </el-descriptions-item>
      <el-descriptions-item label="SKU 数量">{{ product.skus.length }}</el-descriptions-item>
      <el-descriptions-item label="主推 SKU 说明" :span="3">
        {{ product.main_sku_note || '未填写' }}
      </el-descriptions-item>
    </el-descriptions>
  </div>
</template>

<style scoped>
.panel-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
  gap: 12px;
}
</style>
