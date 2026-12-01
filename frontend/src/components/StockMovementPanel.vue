<script setup lang="ts">
import { onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'

import { api, type Sku, type StockMovement } from '../api/client'

const props = defineProps<{ skus: Sku[] }>()

const REASON_TEXT: Record<string, string> = {
  create: '创建',
  manual: '手动修改',
  import: '导入',
  adjust: '调整',
}

const skuId = ref<number | null>(props.skus[0]?.id ?? null)
const rows = ref<StockMovement[]>([])
const loading = ref(false)

async function load() {
  if (!skuId.value) {
    rows.value = []
    return
  }
  loading.value = true
  try {
    rows.value = await api.stockMovements.list(skuId.value)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '库存流水加载失败')
  } finally {
    loading.value = false
  }
}

function formatTime(value: string): string {
  return value ? value.replace('T', ' ').slice(0, 19) : '-'
}

watch(
  () => props.skus,
  (list) => {
    if (!list.some((item) => item.id === skuId.value)) {
      skuId.value = list[0]?.id ?? null
    }
    load()
  },
)

watch(skuId, load)
onMounted(load)
</script>

<template>
  <div v-loading="loading">
    <div class="panel-head">
      <span class="panel-title">库存流水</span>
      <el-space>
        <el-select v-model="skuId" size="small" style="width: 150px" placeholder="选择 SKU">
          <el-option
            v-for="sku in skus"
            :key="sku.id"
            :label="sku.spec_name"
            :value="sku.id"
          />
        </el-select>
        <el-button size="small" @click="load">刷新</el-button>
      </el-space>
    </div>

    <el-table :data="rows" size="small" stripe empty-text="暂无流水（期初示例数据不写流水）">
      <el-table-column label="时间" width="160">
        <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
      </el-table-column>
      <el-table-column label="变动" width="80">
        <template #default="{ row }">
          <el-text :type="row.delta >= 0 ? 'success' : 'danger'">
            {{ row.delta > 0 ? `+${row.delta}` : row.delta }}
          </el-text>
        </template>
      </el-table-column>
      <el-table-column prop="stock_before" label="变动前" width="80" />
      <el-table-column prop="stock_after" label="变动后" width="80" />
      <el-table-column label="原因" width="90">
        <template #default="{ row }">{{ REASON_TEXT[row.reason] ?? row.reason }}</template>
      </el-table-column>
      <el-table-column prop="operator" label="操作人" min-width="90" />
    </el-table>
  </div>
</template>

<style scoped>
.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  margin-bottom: 8px;
}

.panel-title {
  font-weight: 600;
}
</style>
