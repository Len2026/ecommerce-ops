<script setup lang="ts">
import { computed, nextTick, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'

import { api, type Competitor } from '../api/client'
import { formatMoney } from '../utils/format'

const props = defineProps<{ productId: number; competitors: Competitor[] }>()
const emit = defineEmits<{ (e: 'changed'): void }>()

const dialogVisible = ref(false)
const saving = ref(false)
const editing = ref<Competitor | null>(null)
const formRef = ref<FormInstance>()

const form = reactive({
  name: '',
  price: 0,
  selling_points: '',
  notes: '',
})

const title = computed(() => (editing.value ? '编辑竞品' : '新增竞品'))
const rules: FormRules = {
  name: [{ required: true, message: '请输入竞品名称', trigger: 'blur' }],
}

function openCreate() {
  editing.value = null
  Object.assign(form, { name: '', price: 0, selling_points: '', notes: '' })
  dialogVisible.value = true
  nextTick(() => formRef.value?.clearValidate())
}

function openEdit(row: Competitor) {
  editing.value = row
  Object.assign(form, {
    name: row.name,
    price: row.price,
    selling_points: row.selling_points ?? '',
    notes: row.notes ?? '',
  })
  dialogVisible.value = true
  nextTick(() => formRef.value?.clearValidate())
}

async function submit() {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  const payload = {
    name: form.name.trim(),
    price: Number(form.price),
    selling_points: form.selling_points.trim() || null,
    notes: form.notes.trim() || null,
  }

  saving.value = true
  try {
    if (editing.value) {
      await api.competitors.update(editing.value.id, payload)
      ElMessage.success('竞品已更新')
    } else {
      await api.competitors.create(props.productId, payload)
      ElMessage.success('竞品已新增')
    }
    dialogVisible.value = false
    emit('changed')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '保存失败')
  } finally {
    saving.value = false
  }
}

async function remove(row: Competitor) {
  try {
    await ElMessageBox.confirm(`确认删除竞品「${row.name}」？`, '删除确认', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await api.competitors.remove(row.id)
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
      <el-text type="info" size="small">竞品仅支持手工录入，不抓取平台数据</el-text>
      <el-button type="primary" size="small" @click="openCreate">新增竞品</el-button>
    </div>

    <el-table :data="competitors" stripe empty-text="还没有录入竞品">
      <el-table-column prop="name" label="竞品名称" min-width="180" />
      <el-table-column label="售价" width="120">
        <template #default="{ row }">
          <span class="price-text">{{ formatMoney(row.price) }}</span>
        </template>
      </el-table-column>
      <el-table-column prop="selling_points" label="核心卖点" min-width="220" show-overflow-tooltip />
      <el-table-column prop="notes" label="备注 / 痛点" min-width="200" show-overflow-tooltip />
      <el-table-column label="操作" width="130">
        <template #default="{ row }">
          <el-button link type="primary" size="small" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" size="small" @click="remove(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-dialog v-model="dialogVisible" :title="title" width="520px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
        <el-form-item label="竞品名称" prop="name">
          <el-input v-model="form.name" maxlength="128" placeholder="如：某头部品牌 防晒衣 Pro" />
        </el-form-item>
        <el-form-item label="售价">
          <el-input-number v-model="form.price" :min="0" :precision="2" :step="10" />
        </el-form-item>
        <el-form-item label="核心卖点">
          <el-input
            v-model="form.selling_points"
            type="textarea"
            :rows="3"
            placeholder="如：UPF50+ 防晒指数高、直播曝光大"
          />
        </el-form-item>
        <el-form-item label="备注 / 痛点">
          <el-input
            v-model="form.notes"
            type="textarea"
            :rows="3"
            placeholder="如：透气性差，夏天闷汗"
          />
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
