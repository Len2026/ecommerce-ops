<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'

import { api, type CreativePlan, type CreativePlanType, type Diagnosis } from '../api/client'
import CreativePlanCard from './CreativePlanCard.vue'

const props = defineProps<{ productId: number }>()

const activeType = ref<CreativePlanType>('image')
const imagePlans = ref<CreativePlan[]>([])
const scriptPlans = ref<CreativePlan[]>([])
const latestDiagnosis = ref<Diagnosis | null>(null)
const loading = ref(false)
const generating = ref(false)

const currentPlans = computed(() =>
  activeType.value === 'image' ? imagePlans.value : scriptPlans.value,
)
const typeLabel = computed(() => (activeType.value === 'image' ? '主图方案' : '短视频脚本'))

async function load() {
  loading.value = true
  try {
    const [diagnoses, images, scripts] = await Promise.all([
      api.diagnoses.list(props.productId),
      api.creativePlans.list(props.productId, 'image'),
      api.creativePlans.list(props.productId, 'video_script'),
    ])
    latestDiagnosis.value = diagnoses[0] ?? null
    imagePlans.value = images
    scriptPlans.value = scripts
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '创意方案加载失败')
  } finally {
    loading.value = false
  }
}

async function generate() {
  if (!latestDiagnosis.value) {
    ElMessage.warning('请先在 A 区生成诊断')
    return
  }
  generating.value = true
  try {
    const created = await api.creativePlans.generate(props.productId, activeType.value)
    if (activeType.value === 'image') {
      imagePlans.value = [...created, ...imagePlans.value]
    } else {
      scriptPlans.value = [...created, ...scriptPlans.value]
    }
    ElMessage.success(`已生成 ${created.length} 组${typeLabel.value}（Mock，可编辑）`)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '生成失败')
  } finally {
    generating.value = false
  }
}

function replacePlan(updated: CreativePlan) {
  const list = updated.type === 'image' ? imagePlans : scriptPlans
  const index = list.value.findIndex((item) => item.id === updated.id)
  if (index >= 0) {
    list.value[index] = updated
  }
}

watch(
  () => props.productId,
  () => {
    imagePlans.value = []
    scriptPlans.value = []
    latestDiagnosis.value = null
    load()
  },
)

onMounted(load)
</script>

<template>
  <div v-loading="loading">
    <div class="workshop-toolbar">
      <el-radio-group v-model="activeType" size="small">
        <el-radio-button value="image">主图方案（{{ imagePlans.length }}）</el-radio-button>
        <el-radio-button value="video_script">短视频脚本（{{ scriptPlans.length }}）</el-radio-button>
      </el-radio-group>
      <el-space>
        <el-tag v-if="latestDiagnosis" type="info" size="small" effect="plain">
          基于诊断 #{{ latestDiagnosis.id }}
        </el-tag>
        <el-tooltip :disabled="Boolean(latestDiagnosis)" content="请先在 A 区生成诊断">
          <span>
            <el-button
              size="small"
              type="primary"
              :loading="generating"
              :disabled="!latestDiagnosis"
              @click="generate"
            >
              生成{{ typeLabel }}
            </el-button>
          </span>
        </el-tooltip>
      </el-space>
    </div>

    <el-alert
      v-if="!latestDiagnosis"
      type="warning"
      :closable="false"
      show-icon
      title="还没有诊断结论"
      description="创意方案基于该商品最新一条诊断生成，请先在 A 区「生成诊断」。"
    />
    <el-empty
      v-else-if="currentPlans.length === 0"
      :description="`还没有${typeLabel}，点右上角生成（一次至少 3 组）`"
    />
    <el-space v-else direction="vertical" size="middle" fill>
      <CreativePlanCard
        v-for="plan in currentPlans"
        :key="plan.id"
        :plan="plan"
        @updated="replacePlan"
      />
    </el-space>
  </div>
</template>

<style scoped>
.workshop-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}
</style>
