<script setup lang="ts">
import { computed, onMounted, onUnmounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import {
  api,
  type Asset,
  type AssetTask,
  type AssetTaskStatus,
  type AssetTaskType,
  type CreativePlan,
} from '../api/client'
import AssetGallery from './AssetGallery.vue'

const props = defineProps<{ productId: number }>()

const POLL_MS = 2000

const STATUS_TEXT: Record<AssetTaskStatus, string> = {
  pending: '排队中',
  running: '生成中',
  succeeded: '已成功',
  failed: '失败',
  timeout: '超时',
  cancelled: '已取消',
}
const STATUS_TAG: Record<AssetTaskStatus, 'info' | 'primary' | 'success' | 'danger' | 'warning'> = {
  pending: 'info',
  running: 'primary',
  succeeded: 'success',
  failed: 'danger',
  timeout: 'warning',
  cancelled: 'info',
}
const TIMELINE_TYPE: Record<
  AssetTaskStatus,
  'info' | 'primary' | 'success' | 'danger' | 'warning'
> = {
  pending: 'info',
  running: 'primary',
  succeeded: 'success',
  failed: 'danger',
  timeout: 'warning',
  cancelled: 'info',
}

const tasks = ref<AssetTask[]>([])
const assets = ref<Asset[]>([])
const plans = ref<CreativePlan[]>([])
const loading = ref(false)
const creating = ref(false)
const dialogVisible = ref(false)

const form = reactive({
  type: 'image' as AssetTaskType,
  plan_id: null as number | null,
  force_fail: false,
  force_timeout: false,
})

const planOptions = computed(() => plans.value.filter((plan) => plan.type === form.type))
const activeCount = computed(
  () => tasks.value.filter((task) => task.status === 'pending' || task.status === 'running').length,
)

let timer: number | undefined

function hasActive(): boolean {
  return tasks.value.some((task) => task.status === 'pending' || task.status === 'running')
}

async function loadTasks() {
  tasks.value = await api.assetTasks.list(props.productId)
}

async function loadAssets() {
  assets.value = await api.assets.list(props.productId)
}

async function loadPlans() {
  plans.value = await api.creativePlans.list(props.productId)
}

async function load() {
  loading.value = true
  try {
    await Promise.all([loadTasks(), loadAssets(), loadPlans()])
    if (hasActive()) startPolling()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '素材模块加载失败')
  } finally {
    loading.value = false
  }
}

async function pollTick() {
  const succeededBefore = tasks.value.filter((task) => task.status === 'succeeded').length
  try {
    await loadTasks()
  } catch {
    stopPolling()
    return
  }
  const succeededAfter = tasks.value.filter((task) => task.status === 'succeeded').length
  if (succeededAfter > succeededBefore) await loadAssets()
  if (!hasActive()) stopPolling()
}

function startPolling() {
  if (timer !== undefined) return
  timer = window.setInterval(pollTick, POLL_MS)
}

function stopPolling() {
  if (timer !== undefined) {
    window.clearInterval(timer)
    timer = undefined
  }
}

function openCreate() {
  form.type = 'image'
  form.plan_id = null
  form.force_fail = false
  form.force_timeout = false
  dialogVisible.value = true
}

function onTypeChange() {
  form.plan_id = null
}

async function submitCreate() {
  creating.value = true
  try {
    await api.assetTasks.create(props.productId, {
      type: form.type,
      plan_id: form.plan_id,
      force_fail: form.force_fail,
      force_timeout: form.force_timeout,
    })
    ElMessage.success('任务已创建，状态每 2 秒自动刷新')
    dialogVisible.value = false
    await loadTasks()
    startPolling()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '任务创建失败')
  } finally {
    creating.value = false
  }
}

async function cancelTask(task: AssetTask) {
  try {
    await ElMessageBox.confirm(`确认取消任务 #${task.id}？`, '取消任务', {
      type: 'warning',
      confirmButtonText: '取消任务',
      cancelButtonText: '返回',
    })
  } catch {
    return
  }
  try {
    await api.assetTasks.cancel(task.id)
    ElMessage.success('任务已取消')
    await loadTasks()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '取消失败')
  }
}

async function retryTask(task: AssetTask) {
  try {
    await api.assetTasks.retry(task.id)
    ElMessage.success(`已重新入队（第 ${task.retry_count + 1} 次重试）`)
    await loadTasks()
    startPolling()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '重试失败')
  }
}

function formatTime(value: string): string {
  return value.replace('T', ' ').slice(0, 19)
}

function progressStatus(status: AssetTaskStatus): '' | 'success' | 'exception' | 'warning' {
  if (status === 'succeeded') return 'success'
  if (status === 'failed') return 'exception'
  if (status === 'timeout') return 'warning'
  return ''
}

watch(
  () => props.productId,
  () => {
    stopPolling()
    tasks.value = []
    assets.value = []
    plans.value = []
    load()
  },
)

onMounted(load)
onUnmounted(stopPolling)
</script>

<template>
  <div v-loading="loading">
    <div class="workshop-toolbar">
      <el-space>
        <el-text type="info" size="small">
          进程内队列执行，状态每 2 秒轮询；演示失败/超时可在发起任务时勾选
        </el-text>
        <el-tag v-if="activeCount > 0" type="primary" size="small" effect="plain">
          {{ activeCount }} 个任务进行中
        </el-tag>
      </el-space>
      <el-button size="small" type="primary" @click="openCreate">发起素材生成</el-button>
    </div>

    <el-divider content-position="left">任务时间线</el-divider>
    <el-empty v-if="tasks.length === 0" description="还没有任务，点「发起素材生成」" :image-size="80" />
    <el-timeline v-else>
      <el-timeline-item
        v-for="task in tasks"
        :key="task.id"
        :timestamp="formatTime(task.created_at)"
        :type="TIMELINE_TYPE[task.status]"
      >
        <div class="task-head">
          <el-space wrap>
            <span class="task-title">
              #{{ task.id }} · {{ task.type === 'image' ? '图片生成' : '视频生成' }}
            </span>
            <el-tag :type="STATUS_TAG[task.status]" size="small" effect="plain">
              {{ STATUS_TEXT[task.status] }}
            </el-tag>
            <el-tag v-if="task.plan_id" type="info" size="small" effect="plain">
              方案 #{{ task.plan_id }}
            </el-tag>
            <el-text v-if="task.retry_count > 0" type="info" size="small">
              已重试 {{ task.retry_count }} 次
            </el-text>
          </el-space>
          <el-space>
            <el-button
              v-if="task.status === 'pending' || task.status === 'running'"
              link
              type="danger"
              size="small"
              @click="cancelTask(task)"
            >
              取消
            </el-button>
            <el-button
              v-if="task.status === 'failed' || task.status === 'timeout'"
              link
              type="primary"
              size="small"
              @click="retryTask(task)"
            >
              重试
            </el-button>
          </el-space>
        </div>
        <el-progress
          :percentage="task.progress"
          :status="progressStatus(task.status)"
          :stroke-width="8"
        />
        <el-text v-if="task.error" type="danger" size="small">{{ task.error }}</el-text>
      </el-timeline-item>
    </el-timeline>

    <el-divider content-position="left">素材库（{{ assets.length }}）</el-divider>
    <AssetGallery :assets="assets" @changed="loadAssets" />

    <el-dialog v-model="dialogVisible" title="发起素材生成任务" width="480px" destroy-on-close>
      <el-form :model="form" label-width="110px">
        <el-form-item label="素材类型">
          <el-radio-group v-model="form.type" @change="onTypeChange">
            <el-radio value="image">图片</el-radio>
            <el-radio value="video_script">视频</el-radio>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="关联创意方案">
          <el-select v-model="form.plan_id" clearable placeholder="可不关联" style="width: 100%">
            <el-option
              v-for="plan in planOptions"
              :key="plan.id"
              :label="`#${plan.id} ${plan.title}`"
              :value="plan.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="演示开关">
          <el-space direction="vertical" alignment="flex-start">
            <el-checkbox v-model="form.force_fail">模拟失败（force_fail）</el-checkbox>
            <el-checkbox v-model="form.force_timeout">
              模拟超时（force_timeout，超过配置超时秒数后标记 timeout）
            </el-checkbox>
          </el-space>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="creating" @click="submitCreate">创建任务</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.workshop-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.task-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 6px;
}

.task-title {
  font-weight: 600;
}
</style>
