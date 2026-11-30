<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { api, type Health, type Product } from '../api/client'

const health = ref<Health | null>(null)
const products = ref<Product[]>([])
const loading = ref(false)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    const [healthData, productList] = await Promise.all([api.health(), api.products()])
    health.value = healthData
    products.value = productList
  } catch (err) {
    error.value = err instanceof Error ? err.message : String(err)
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <el-space direction="vertical" size="large" fill>
    <el-alert
      v-if="error"
      type="error"
      :closable="false"
      show-icon
      title="后端连接失败"
      :description="`${error}（请确认后端已在 8000 端口启动）`"
    />

    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>服务状态</span>
          <el-button size="small" :loading="loading" @click="load">重新检测</el-button>
        </div>
      </template>
      <el-descriptions :column="4" border>
        <el-descriptions-item label="接口状态">
          <el-tag :type="health?.status === 'ok' ? 'success' : 'info'">
            {{ health?.status ?? '未知' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="数据库">
          <el-tag :type="health?.database === 'ok' ? 'success' : 'info'">
            {{ health?.database ?? '未知' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="服务版本">{{ health?.version ?? '-' }}</el-descriptions-item>
        <el-descriptions-item label="运行环境">{{ health?.env ?? '-' }}</el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div class="card-header">
          <span>示例商品（M0 只读）</span>
          <el-tag type="warning" effect="plain">共 {{ products.length }} 个</el-tag>
        </div>
      </template>
      <el-table v-loading="loading" :data="products" stripe>
        <el-table-column prop="name" label="商品名称" min-width="160" />
        <el-table-column prop="shop_name" label="所属店铺" min-width="140" />
        <el-table-column prop="category" label="品类" width="110" />
        <el-table-column label="售价" width="110">
          <template #default="{ row }">¥ {{ Number(row.price).toFixed(2) }}</template>
        </el-table-column>
        <el-table-column prop="main_sku_note" label="主推 SKU 说明" min-width="220" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'on_sale' ? 'success' : 'info'">
              {{ row.status === 'on_sale' ? '在售' : '暂停' }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
      <el-text size="small" type="info">
        M1 将在此页补齐店铺卡片、概览数字、库存预警与商品搜索。
      </el-text>
    </el-card>
  </el-space>
</template>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
</style>
