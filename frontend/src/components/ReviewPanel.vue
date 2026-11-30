<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { marked } from 'marked'

import { api, type MetricRecord, type MetricRecordPayload, type ReviewReport } from '../api/client'
import { buildReportMarkdown } from '../utils/reportMarkdown'

const props = defineProps<{ productId: number }>()
const emit = defineEmits<{ (e: 'diagnosis-created'): void }>()

function emptyForm(): MetricRecordPayload {
  return {
    period_note: '近7天',
    gmv: 0,
    impressions: 0,
    clicks: 0,
    conversions: 0,
    roi: 0,
    target_gmv: 0,
    target_ctr: 0,
    target_cvr: 0,
  }
}

const metrics = ref<MetricRecord[]>([])
const reports = ref<ReviewReport[]>([])
const loading = ref(false)
const saving = ref(false)
const generating = ref(false)
const transferring = ref(false)
const editingId = ref<number | null>(null)
const currentReportId = ref<number | null>(null)
const form = reactive<MetricRecordPayload>(emptyForm())

const currentReport = computed(
  () => reports.value.find((report) => report.id === currentReportId.value) ?? null,
)
const reportHtml = computed(() => {
  const report = currentReport.value
  if (!report) return ''
  return marked.parse(buildReportMarkdown(report.content), { async: false }) as string
})
const hasActions = computed(
  () => (currentReport.value?.content.performance_review.action_items.length ?? 0) > 0,
)

async function load() {
  loading.value = true
  try {
    const [metricList, reportList] = await Promise.all([
      api.metrics.list(props.productId),
      api.reviewReports.list(props.productId),
    ])
    metrics.value = metricList
    reports.value = reportList
    if (!reportList.some((item) => item.id === currentReportId.value)) {
      currentReportId.value = reportList[0]?.id ?? null
    }
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '经营数据加载失败')
  } finally {
    loading.value = false
  }
}

function resetForm() {
  editingId.value = null
  Object.assign(form, emptyForm())
}

function editRecord(record: MetricRecord) {
  editingId.value = record.id
  Object.assign(form, {
    period_note: record.period_note,
    gmv: record.gmv,
    impressions: record.impressions,
    clicks: record.clicks,
    conversions: record.conversions,
    roi: record.roi,
    target_gmv: record.target_gmv,
    target_ctr: record.target_ctr,
    target_cvr: record.target_cvr,
  })
}

async function submit() {
  const periodNote = form.period_note.trim()
  if (!periodNote) {
    ElMessage.warning('请填写周期说明，如「近7天」')
    return
  }
  saving.value = true
  try {
    const payload: MetricRecordPayload = { ...form, period_note: periodNote }
    if (editingId.value) {
      await api.metrics.update(editingId.value, payload)
      ElMessage.success('经营数据已更新')
    } else {
      await api.metrics.create(props.productId, payload)
      ElMessage.success('经营数据已保存，CTR / CVR 已按曝光/点击/转化自动计算')
    }
    resetForm()
    metrics.value = await api.metrics.list(props.productId)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '保存失败')
  } finally {
    saving.value = false
  }
}

async function removeRecord(record: MetricRecord) {
  try {
    await ElMessageBox.confirm(`确认删除「${record.period_note}」这条经营数据？`, '删除确认', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await api.metrics.remove(record.id)
    ElMessage.success('已删除')
    if (editingId.value === record.id) resetForm()
    metrics.value = await api.metrics.list(props.productId)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '删除失败')
  }
}

async function generateReport() {
  if (metrics.value.length === 0) {
    ElMessage.warning('请先回填一条经营数据再生成复盘报告')
    return
  }
  generating.value = true
  try {
    const created = await api.reviewReports.generate(props.productId)
    reports.value = [created, ...reports.value]
    currentReportId.value = created.id
    ElMessage.success('复盘报告已生成（Mock）')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '生成失败')
  } finally {
    generating.value = false
  }
}

async function transferToDiagnosis() {
  if (!currentReport.value) return
  try {
    await ElMessageBox.confirm(
      '将按本报告的行动项新建一条诊断草稿（写入优化方向并保留来源），继续？',
      '转入下一轮诊断',
      { type: 'warning', confirmButtonText: '转入', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  transferring.value = true
  try {
    const diagnosis = await api.reviewReports.toDiagnosis(currentReport.value.id)
    ElMessage.success(`已新建诊断草稿 #${diagnosis.id}，可在 A 区查看`)
    emit('diagnosis-created')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '转入失败')
  } finally {
    transferring.value = false
  }
}

function formatTime(value: string | null): string {
  return value ? value.replace('T', ' ').slice(0, 19) : '-'
}

watch(
  () => props.productId,
  () => {
    metrics.value = []
    reports.value = []
    currentReportId.value = null
    resetForm()
    load()
  },
)

onMounted(load)
</script>

<template>
  <div v-loading="loading">
    <el-divider content-position="left">经营数据回填（一条记录 = 一个周期汇总）</el-divider>

    <el-form :inline="true" class="metric-form">
      <el-form-item label="周期说明">
        <el-input v-model="form.period_note" size="small" style="width: 130px" placeholder="近7天" />
      </el-form-item>
      <el-form-item label="GMV">
        <el-input-number v-model="form.gmv" :min="0" :precision="2" :step="100" size="small" />
      </el-form-item>
      <el-form-item label="曝光">
        <el-input-number v-model="form.impressions" :min="0" :step="1000" size="small" />
      </el-form-item>
      <el-form-item label="点击">
        <el-input-number v-model="form.clicks" :min="0" :step="10" size="small" />
      </el-form-item>
      <el-form-item label="转化">
        <el-input-number v-model="form.conversions" :min="0" :step="1" size="small" />
      </el-form-item>
      <el-form-item label="ROI">
        <el-input-number v-model="form.roi" :min="0" :precision="2" :step="0.1" size="small" />
      </el-form-item>
      <el-form-item label="目标 GMV">
        <el-input-number v-model="form.target_gmv" :min="0" :precision="2" :step="100" size="small" />
      </el-form-item>
      <el-form-item label="目标 CTR(%)">
        <el-input-number v-model="form.target_ctr" :min="0" :precision="2" :step="0.1" size="small" />
      </el-form-item>
      <el-form-item label="目标 CVR(%)">
        <el-input-number v-model="form.target_cvr" :min="0" :precision="2" :step="0.1" size="small" />
      </el-form-item>
      <el-form-item>
        <el-space>
          <el-button size="small" type="primary" :loading="saving" @click="submit">
            {{ editingId ? '保存修改' : '保存经营数据' }}
          </el-button>
          <el-button v-if="editingId" size="small" @click="resetForm">取消编辑</el-button>
        </el-space>
      </el-form-item>
    </el-form>
    <el-text type="info" size="small">
      CTR / CVR 由后端按 点击÷曝光、转化÷点击 计算（百分比）；ROI 为回填值。
    </el-text>

    <el-table :data="metrics" stripe empty-text="还没有经营数据" class="metric-table">
      <el-table-column prop="period_note" label="周期" min-width="100" />
      <el-table-column label="GMV" width="120">
        <template #default="{ row }">¥{{ Number(row.gmv).toFixed(2) }}</template>
      </el-table-column>
      <el-table-column prop="impressions" label="曝光" width="100" />
      <el-table-column prop="clicks" label="点击" width="90" />
      <el-table-column prop="conversions" label="转化" width="90" />
      <el-table-column label="CTR" width="90">
        <template #default="{ row }">{{ Number(row.ctr).toFixed(2) }}%</template>
      </el-table-column>
      <el-table-column label="CVR" width="90">
        <template #default="{ row }">{{ Number(row.cvr).toFixed(2) }}%</template>
      </el-table-column>
      <el-table-column label="ROI" width="80">
        <template #default="{ row }">{{ Number(row.roi).toFixed(2) }}</template>
      </el-table-column>
      <el-table-column label="目标 GMV" width="120">
        <template #default="{ row }">¥{{ Number(row.target_gmv).toFixed(2) }}</template>
      </el-table-column>
      <el-table-column label="目标 CTR" width="100">
        <template #default="{ row }">{{ Number(row.target_ctr).toFixed(2) }}%</template>
      </el-table-column>
      <el-table-column label="目标 CVR" width="100">
        <template #default="{ row }">{{ Number(row.target_cvr).toFixed(2) }}%</template>
      </el-table-column>
      <el-table-column label="操作" width="130" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" size="small" @click="editRecord(row)">编辑</el-button>
          <el-button link type="danger" size="small" @click="removeRecord(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-divider content-position="left">复盘报告</el-divider>

    <div class="report-toolbar">
      <el-space wrap>
        <el-select
          v-if="reports.length > 0"
          v-model="currentReportId"
          size="small"
          style="width: 240px"
          placeholder="选择报告版本"
        >
          <el-option
            v-for="report in reports"
            :key="report.id"
            :label="`报告 #${report.id} · ${formatTime(report.created_at)}`"
            :value="report.id"
          />
        </el-select>
        <el-tag v-if="reports.length > 0" type="info" size="small" effect="plain">
          共 {{ reports.length }} 份
        </el-tag>
      </el-space>
      <el-space>
        <el-button size="small" :loading="generating" type="primary" @click="generateReport">
          生成复盘报告
        </el-button>
        <el-button
          size="small"
          type="success"
          :disabled="!currentReport || !hasActions"
          :loading="transferring"
          @click="transferToDiagnosis"
        >
          行动项转入下一轮诊断
        </el-button>
      </el-space>
    </div>

    <el-empty
      v-if="!currentReport && !loading"
      description="还没有复盘报告：先回填经营数据，再点「生成复盘报告」"
      :image-size="80"
    />
    <div v-else class="report-markdown" v-html="reportHtml" />
  </div>
</template>

<style scoped>
.metric-form {
  margin-bottom: 8px;
}

.metric-table {
  margin-top: 12px;
}

.report-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}

.report-markdown {
  padding: 12px 16px;
  border: 1px solid var(--el-border-color-lighter);
  border-radius: 6px;
  background: var(--el-bg-color);
  line-height: 1.8;
}

.report-markdown :deep(h2) {
  font-size: 16px;
  margin: 18px 0 8px;
  padding-bottom: 4px;
  border-bottom: 1px solid var(--el-border-color-lighter);
}

.report-markdown :deep(h2:first-child) {
  margin-top: 0;
}

.report-markdown :deep(table) {
  width: 100%;
  border-collapse: collapse;
  margin: 8px 0;
  font-size: 13px;
}

.report-markdown :deep(th),
.report-markdown :deep(td) {
  border: 1px solid var(--el-border-color-lighter);
  padding: 6px 8px;
  text-align: left;
}

.report-markdown :deep(th) {
  background: var(--el-fill-color-light);
}

.report-markdown :deep(ul),
.report-markdown :deep(ol) {
  padding-left: 20px;
  margin: 4px 0;
}

.report-markdown :deep(p) {
  margin: 6px 0;
}
</style>
