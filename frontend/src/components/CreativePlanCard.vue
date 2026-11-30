<script setup lang="ts">
import { computed, onMounted, reactive, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import {
  api,
  type CreativePlan,
  type CreativePlanStatus,
  type ImagePlanContent,
  type VideoScriptContent,
  type VideoShot,
} from '../api/client'

const props = defineProps<{ plan: CreativePlan }>()
const emit = defineEmits<{ (e: 'updated', plan: CreativePlan): void }>()

const STATUS_TEXT: Record<CreativePlanStatus, string> = {
  draft: '草稿',
  confirmed: '已确认',
  archived: '已归档',
}
const STATUS_TYPE: Record<CreativePlanStatus, 'info' | 'success' | 'warning'> = {
  draft: 'info',
  confirmed: 'success',
  archived: 'warning',
}

const isImage = computed(() => props.plan.type === 'image')
const title = ref(props.plan.title)
const saving = ref(false)

const imageDraft = reactive<ImagePlanContent>({
  layout: '',
  headline: '',
  selling_point: '',
  visual_suggestion: '',
})
const scriptDraft = reactive<VideoScriptContent>({
  hook: '',
  shots: [] as VideoShot[],
  cta: '',
})

function syncFromPlan() {
  title.value = props.plan.title
  if (props.plan.type === 'image') {
    const content = props.plan.content as ImagePlanContent
    imageDraft.layout = content.layout ?? ''
    imageDraft.headline = content.headline ?? ''
    imageDraft.selling_point = content.selling_point ?? ''
    imageDraft.visual_suggestion = content.visual_suggestion ?? ''
  } else {
    const content = props.plan.content as VideoScriptContent
    scriptDraft.hook = content.hook ?? ''
    scriptDraft.cta = content.cta ?? ''
    scriptDraft.shots = (content.shots ?? []).map((shot) => ({
      scene: shot.scene ?? '',
      line: shot.line ?? '',
    }))
  }
}

function buildContent(): ImagePlanContent | VideoScriptContent {
  if (isImage.value) return { ...imageDraft }
  return {
    hook: scriptDraft.hook,
    shots: scriptDraft.shots.map((shot) => ({ ...shot })),
    cta: scriptDraft.cta,
  }
}

async function save(silent = false): Promise<boolean> {
  saving.value = true
  try {
    const updated = await api.creativePlans.update(props.plan.id, {
      title: title.value,
      content: buildContent(),
    })
    emit('updated', updated)
    if (!silent) ElMessage.success('已保存')
    return true
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '保存失败')
    return false
  } finally {
    saving.value = false
  }
}

async function confirm() {
  const saved = await save(true)
  if (!saved) return
  try {
    const updated = await api.creativePlans.confirm(props.plan.id)
    emit('updated', updated)
    ElMessage.success('已确认')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '确认失败')
  }
}

async function archive() {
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
    const updated = await api.creativePlans.archive(props.plan.id)
    emit('updated', updated)
    ElMessage.success('已归档')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '归档失败')
  }
}

function addShot() {
  scriptDraft.shots.push({ scene: '', line: '' })
}

function removeShot(index: number) {
  scriptDraft.shots.splice(index, 1)
}

watch(() => props.plan, syncFromPlan)
onMounted(syncFromPlan)
</script>

<template>
  <el-card shadow="never">
    <template #header>
      <div class="plan-head">
        <el-input v-model="title" size="small" maxlength="128" class="plan-title" />
        <el-space>
          <el-tag v-if="plan.diagnosis_id" type="info" size="small" effect="plain">
            诊断 #{{ plan.diagnosis_id }}
          </el-tag>
          <el-tag :type="STATUS_TYPE[plan.status]" size="small" effect="plain">
            {{ STATUS_TEXT[plan.status] }}
          </el-tag>
        </el-space>
      </div>
    </template>

    <el-form v-if="isImage" label-position="top">
      <el-form-item label="构图版式">
        <el-input v-model="imageDraft.layout" type="textarea" :rows="2" />
      </el-form-item>
      <el-form-item label="核心文案">
        <el-input v-model="imageDraft.headline" type="textarea" :rows="2" />
      </el-form-item>
      <el-form-item label="主打卖点">
        <el-input v-model="imageDraft.selling_point" />
      </el-form-item>
      <el-form-item label="视觉呈现建议">
        <el-input v-model="imageDraft.visual_suggestion" type="textarea" :rows="3" />
      </el-form-item>
    </el-form>

    <el-form v-else label-position="top">
      <el-form-item label="开头 3 秒钩子">
        <el-input v-model="scriptDraft.hook" type="textarea" :rows="2" />
      </el-form-item>
      <el-form-item label="分镜列表（画面描述 + 口播台词）">
        <div class="shots">
          <div v-for="(shot, index) in scriptDraft.shots" :key="index" class="shot-row">
            <el-text type="info" size="small">镜头 {{ index + 1 }}</el-text>
            <el-input v-model="shot.scene" type="textarea" :rows="2" placeholder="画面描述" />
            <el-input v-model="shot.line" type="textarea" :rows="2" placeholder="口播台词" />
            <el-button link type="danger" size="small" @click="removeShot(index)">删除镜头</el-button>
          </div>
          <el-button link type="primary" size="small" @click="addShot">+ 添加镜头</el-button>
        </div>
      </el-form-item>
      <el-form-item label="促单转化话术">
        <el-input v-model="scriptDraft.cta" type="textarea" :rows="2" />
      </el-form-item>
    </el-form>

    <div class="plan-footer">
      <el-text type="info" size="small">确认时会先保存当前编辑内容</el-text>
      <el-space>
        <el-button size="small" :loading="saving" @click="save()">保存</el-button>
        <el-button size="small" type="success" :disabled="plan.status === 'confirmed'" @click="confirm">
          确认
        </el-button>
        <el-button size="small" type="warning" :disabled="plan.status === 'archived'" @click="archive">
          归档
        </el-button>
      </el-space>
    </div>
  </el-card>
</template>

<style scoped>
.plan-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.plan-title {
  max-width: 460px;
}

.plan-footer {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.shots {
  width: 100%;
}

.shot-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  grid-template-areas:
    'label action'
    'scene line';
  gap: 8px;
  align-items: center;
  padding: 8px 0;
  border-bottom: 1px dashed var(--el-border-color-lighter);
}

.shot-row > :nth-child(1) {
  grid-area: label;
}

.shot-row > :nth-child(2) {
  grid-area: scene;
}

.shot-row > :nth-child(3) {
  grid-area: line;
}

.shot-row > :nth-child(4) {
  grid-area: action;
  justify-self: end;
}
</style>
