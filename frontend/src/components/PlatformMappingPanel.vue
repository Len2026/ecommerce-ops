<script setup lang="ts">
import { onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import { api, type PlatformMapping, type Sku } from '../api/client'

const props = defineProps<{ skus: Sku[] }>()

const skuId = ref<number | null>(props.skus[0]?.id ?? null)
const rows = ref<PlatformMapping[]>([])
const loading = ref(false)
const saving = ref(false)
const form = reactive({ platform: '淘宝', platform_spec_name: '' })

async function load() {
  if (!skuId.value) {
    rows.value = []
    return
  }
  loading.value = true
  try {
    rows.value = await api.platformMappings.list(skuId.value)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '平台映射加载失败')
  } finally {
    loading.value = false
  }
}

async function add() {
  if (!skuId.value) return
  const platform = form.platform.trim()
  const specName = form.platform_spec_name.trim()
  if (!platform || !specName) {
    ElMessage.warning('平台与外部规格名称都必须填写')
    return
  }
  saving.value = true
  try {
    await api.platformMappings.create(skuId.value, {
      platform,
      platform_spec_name: specName,
    })
    form.platform_spec_name = ''
    ElMessage.success('平台映射已添加')
    await load()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '添加失败')
  } finally {
    saving.value = false
  }
}

async function remove(mapping: PlatformMapping) {
  try {
    await ElMessageBox.confirm(
      `确认删除「${mapping.platform} · ${mapping.platform_spec_name}」映射？`,
      '删除映射',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    await api.platformMappings.remove(mapping.id)
    ElMessage.success('已删除')
    await load()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '删除失败')
  }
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
      <span class="panel-title">平台规格映射</span>
      <el-select v-model="skuId" size="small" style="width: 150px" placeholder="选择 SKU">
        <el-option v-for="sku in skus" :key="sku.id" :label="sku.spec_name" :value="sku.id" />
      </el-select>
    </div>

    <el-form :inline="true" size="small" class="mapping-form">
      <el-form-item label="平台">
        <el-input v-model="form.platform" style="width: 100px" maxlength="32" />
      </el-form-item>
      <el-form-item label="外部规格">
        <el-input
          v-model="form.platform_spec_name"
          style="width: 180px"
          maxlength="128"
          placeholder="如 颜色分类:雾霾蓝"
        />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :loading="saving" :disabled="!skuId" @click="add">
          添加
        </el-button>
      </el-form-item>
    </el-form>

    <el-table :data="rows" size="small" stripe empty-text="暂无平台映射">
      <el-table-column prop="platform" label="平台" width="100" />
      <el-table-column prop="platform_spec_name" label="外部规格名称" min-width="160" />
      <el-table-column label="操作" width="80">
        <template #default="{ row }">
          <el-button link type="danger" size="small" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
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

.mapping-form {
  margin-bottom: 4px;
}
</style>
