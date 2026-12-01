<script setup lang="ts">
import { computed, nextTick, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'

import { api, type Sku } from '../api/client'
import { formatMoney } from '../utils/format'

const props = defineProps<{ productId: number; skus: Sku[] }>()
const emit = defineEmits<{ (e: 'changed'): void }>()

const dialogVisible = ref(false)
const saving = ref(false)
const editing = ref<Sku | null>(null)
const formRef = ref<FormInstance>()

const form = reactive({
  spec_name: '',
  stock: 0,
  stock_threshold: 10,
  price: 0,
})

const title = computed(() => (editing.value ? '编辑 SKU' : '新增 SKU'))
const rules: FormRules = {
  spec_name: [{ required: true, message: '请输入规格名称', trigger: 'blur' }],
}

function openCreate() {
  editing.value = null
  Object.assign(form, { spec_name: '', stock: 0, stock_threshold: 10, price: 0 })
  dialogVisible.value = true
  nextTick(() => formRef.value?.clearValidate())
}

function openEdit(row: Sku) {
  editing.value = row
  Object.assign(form, {
    spec_name: row.spec_name,
    stock: row.stock,
    stock_threshold: row.stock_threshold,
    price: row.price,
  })
  dialogVisible.value = true
  nextTick(() => formRef.value?.clearValidate())
}

async function submit() {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  const payload = {
    spec_name: form.spec_name.trim(),
    stock: Number(form.stock),
    stock_threshold: Number(form.stock_threshold),
    price: Number(form.price),
  }

  saving.value = true
  try {
    if (editing.value) {
      await api.skus.update(editing.value.id, payload)
      ElMessage.success('SKU 已更新')
    } else {
      await api.skus.create(props.productId, payload)
      ElMessage.success('SKU 已新增')
    }
    dialogVisible.value = false
    emit('changed')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '保存失败')
  } finally {
    saving.value = false
  }
}

async function remove(row: Sku) {
  try {
    await ElMessageBox.confirm(`确认删除 SKU「${row.spec_name}」？`, '删除确认', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await api.skus.remove(row.id)
    ElMessage.success('已删除')
    emit('changed')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '删除失败')
  }
}
</script>

<template>
  <div>
    <div class="panel-toolbar">
      <el-text type="info" size="small">
        库存低于预警阈值（默认 10）时在大盘标记为预警
      </el-text>
      <el-button type="primary" size="small" @click="openCreate">新增 SKU</el-button>
    </div>

    <el-table :data="skus" stripe empty-text="还没有 SKU，先添加多规格">
      <el-table-column prop="spec_name" label="规格名称" min-width="160" />
      <el-table-column prop="stock" label="库存" width="90" />
      <el-table-column prop="stock_threshold" label="预警阈值" width="100" />
      <el-table-column label="售价" width="120">
        <template #default="{ row }">
          <span class="price-text">{{ formatMoney(row.price) }}</span>
        </template>
      </el-table-column>
      <el-table-column label="库存状态" width="110">
        <template #default="{ row }">
          <el-tag :type="row.is_low_stock ? 'danger' : 'success'" effect="plain">
            {{ row.is_low_stock ? '库存预警' : '正常' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="130">
        <template #default="{ row }">
          <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" size="small" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="title" width="480px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="规格名称" prop="spec_name">
          <el-input v-model="form.spec_name" maxlength="128" placeholder="如：象牙白 / M" />
        </el-form-item>
        <el-form-item label="库存">
          <el-input-number v-model="form.stock" :min="0" :step="1" />
        </el-form-item>
        <el-form-item label="预警阈值">
          <el-input-number v-model="form.stock_threshold" :min="0" :step="1" />
        </el-form-item>
        <el-form-item label="售价">
          <el-input-number v-model="form.price" :min="0" :precision="2" :step="10" />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="submit">保存</el-button>
      </template>
    </el-dialog>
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
