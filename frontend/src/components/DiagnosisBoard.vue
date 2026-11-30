<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import { api, type Diagnosis, type DiagnosisStatus, type SellingPointItem } from '../api/client'

const props = defineProps<{ productId: number }>()

const STATUS_TEXT: Record<DiagnosisStatus, string> = {
  draft: '草稿',
  confirmed: '已确认',
  archived: '已归档',
}
const STATUS_TYPE: Record<DiagnosisStatus, 'info' | 'success' | 'warning'> = {
  draft: 'info',
  confirmed: 'success',
  archived: 'warning',
}

const diagnoses = ref<Diagnosis[]>([])
const currentId = ref<number | null>(null)
const loading = ref(false)
const generating = ref(false)
const saving = ref(false)

const draft = reactive({
  audience: '',
  price_band_analysis: '',
  selling_point_matrix: [] as SellingPointItem[],
  conversion_blockers: [] as string[],
  optimization_directions: [] as string[],
})

const current = computed(() => diagnoses.value.find((item) => item.id === currentId.value) ?? null)
const isEmpty = computed(() => diagnoses.value.length === 0)

function syncDraft(item: Diagnosis | null) {
  draft.audience = item?.audience ?? ''
  draft.price_band_analysis = item?.price_band_analysis ?? ''
  draft.selling_point_matrix = (item?.selling_point_matrix ?? []).map((row) => ({ ...row }))
  draft.conversion_blockers = [...(item?.conversion_blockers ?? [])]
  draft.optimization_directions = [...(item?.optimization_directions ?? [])]
}

function replaceInList(updated: Diagnosis) {
  const index = diagnoses.value.findIndex((item) => item.id === updated.id)
  if (index >= 0) {
    diagnoses.value[index] = updated
  } else {
    diagnoses.value.unshift(updated)
  }
}

async function load() {
  loading.value = true
  try {
    const list = await api.diagnoses.list(props.productId)
    diagnoses.value = list
    if (!list.some((item) => item.id === currentId.value)) {
      currentId.value = list[0]?.id ?? null
    }
    syncDraft(current.value)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '诊断加载失败')
  } finally {
    loading.value = false
  }
}

async function generate() {
  generating.value = true
  try {
    const created = await api.diagnoses.generate(props.productId)
    diagnoses.value.unshift(created)
    currentId.value = created.id
    syncDraft(created)
    ElMessage.success('诊断已生成（Mock，可编辑）')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '生成失败')
  } finally {
    generating.value = false
  }
}

async function save(silent = false): Promise<boolean> {
  if (!current.value) return false
  saving.value = true
  try {
    const updated = await api.diagnoses.update(current.value.id, {
      audience: draft.audience,
      price_band_analysis: draft.price_band_analysis,
      selling_point_matrix: draft.selling_point_matrix,
      conversion_blockers: draft.conversion_blockers,
      optimization_directions: draft.optimization_directions,
    })
    replaceInList(updated)
    syncDraft(updated)
    if (!silent) ElMessage.success('诊断已保存')
    return true
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '保存失败')
    return false
  } finally {
    saving.value = false
  }
}

async function confirm() {
  if (!current.value) return
  const saved = await save(true)
  if (!saved) return
  try {
    const updated = await api.diagnoses.confirm(current.value.id)
    replaceInList(updated)
    ElMessage.success('诊断已确认')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '确认失败')
  }
}

async function archive() {
  if (!current.value) return
  try {
    await ElMessageBox.confirm('归档后仍可查看与编辑，确认归档？', '归档确认', {
      type: 'warning',
      confirmButtonText: '归档',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    const updated = await api.diagnoses.archive(current.value.id)
    replaceInList(updated)
    ElMessage.success('诊断已归档')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '归档失败')
  }
}

function addMatrixRow() {
  draft.selling_point_matrix.push({ selling_point: '', evidence: '', vs_competitor: '' })
}

function removeMatrixRow(index: number) {
  draft.selling_point_matrix.splice(index, 1)
}

function addBlocker() {
  draft.conversion_blockers.push('')
}

function removeBlocker(index: number) {
  draft.conversion_blockers.splice(index, 1)
}

function addDirection() {
  draft.optimization_directions.push('')
}

function removeDirection(index: number) {
  draft.optimization_directions.splice(index, 1)
}

function formatTime(value: string): string {
  return value.replace('T', ' ').slice(0, 16)
}

watch(
  () => props.productId,
  () => {
    diagnoses.value = []
    currentId.value = null
    load()
  },
)

onMounted(load)
</script>

<template>
  <div v-loading="loading" class="diagnosis-board">
    <div class="board-toolbar">
      <el-space wrap>
        <el-select
          v-if="diagnoses.length > 0"
          v-model="currentId"
          size="small"
          style="width: 250px"
          placeholder="选择诊断版本"
        >
          <el-option
            v-for="item in diagnoses"
            :key="item.id"
            :label="`#${item.id} · ${formatTime(item.created_at)} · ${STATUS_TEXT[item.status]}`"
            :value="item.id"
          />
        </el-select>
        <el-tag v-if="current" :type="STATUS_TYPE[current.status]" effect="plain" size="small">
          {{ STATUS_TEXT[current.status] }}
        </el-tag>
      </el-space>
      <el-space>
        <el-button size="small" :loading="generating" type="primary" @click="generate">
          生成诊断
        </el-button>
      </el-space>
    </div>

    <el-empty v-if="isEmpty && !loading" description="还没有诊断，点「生成诊断」按当前商品与竞品生成一份" />

    <el-form v-else-if="current" label-position="top" class="diagnosis-form">
      <el-form-item label="1. 目标客群">
        <el-input v-model="draft.audience" type="textarea" :rows="3" placeholder="目标客群画像" />
      </el-form-item>

      <el-form-item label="2. 价格带分析">
        <el-input
          v-model="draft.price_band_analysis"
          type="textarea"
          :rows="3"
          placeholder="价格带定位与竞品价差"
        />
      </el-form-item>

      <el-form-item label="3. 核心卖点矩阵">
        <div class="matrix">
          <div
            v-for="(row, index) in draft.selling_point_matrix"
            :key="index"
            class="matrix-row"
          >
            <el-input v-model="row.selling_point" placeholder="卖点" />
            <el-input v-model="row.evidence" placeholder="证据" />
            <el-input v-model="row.vs_competitor" placeholder="与竞品差异" />
            <el-button link type="danger" size="small" @click="removeMatrixRow(index)">删除</el-button>
          </div>
          <el-button link type="primary" size="small" @click="addMatrixRow">+ 添加卖点</el-button>
        </div>
      </el-form-item>

      <el-form-item label="4. 转化卡点">
        <div class="list-block">
          <div v-for="index in draft.conversion_blockers.length" :key="index" class="list-row">
            <el-input v-model="draft.conversion_blockers[index - 1]" type="textarea" :rows="2" />
            <el-button link type="danger" size="small" @click="removeBlocker(index - 1)">
              删除
            </el-button>
          </div>
          <el-button link type="primary" size="small" @click="addBlocker">+ 添加卡点</el-button>
        </div>
      </el-form-item>

      <el-form-item label="5. 优化方向">
        <div class="list-block">
          <div v-for="index in draft.optimization_directions.length" :key="index" class="list-row">
            <el-input v-model="draft.optimization_directions[index - 1]" type="textarea" :rows="2" />
            <el-button link type="danger" size="small" @click="removeDirection(index - 1)">
              删除
            </el-button>
          </div>
          <el-button link type="primary" size="small" @click="addDirection">+ 添加方向</el-button>
        </div>
      </el-form-item>

      <div class="board-footer">
        <el-text type="info" size="small">确认时会先保存当前编辑内容</el-text>
        <el-space>
          <el-button size="small" :loading="saving" @click="save()">保存</el-button>
          <el-button size="small" type="success" :disabled="current.status === 'confirmed'" @click="confirm">
            确认
          </el-button>
          <el-button size="small" type="warning" :disabled="current.status === 'archived'" @click="archive">
            归档
          </el-button>
        </el-space>
      </div>
    </el-form>
  </div>
</template>

<style scoped>
.board-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}

.board-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.matrix {
  width: 100%;
}

.matrix-row {
  display: grid;
  grid-template-columns: 1.1fr 2fr 2fr auto;
  gap: 8px;
  align-items: center;
  margin-bottom: 8px;
}

.list-block {
  width: 100%;
}

.list-row {
  display: grid;
  grid-template-columns: 1fr auto;
  gap: 8px;
  align-items: start;
  margin-bottom: 8px;
}
</style>
