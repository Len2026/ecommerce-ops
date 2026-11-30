<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import { api, type AdDecision, type AdPlan, type AdPlanDecisionPayload } from '../api/client'
import { ROLE_TEXT, currentRole, reviewerText } from '../composables/useRole'

const props = defineProps<{ productId: number }>()

const DECISION_TEXT: Record<AdDecision, string> = {
  pending: '待审批',
  approved: '已采纳',
  rejected: '已驳回',
}
const DECISION_TYPE: Record<AdDecision, 'info' | 'success' | 'danger'> = {
  pending: 'info',
  approved: 'success',
  rejected: 'danger',
}

const plans = ref<AdPlan[]>([])
const loading = ref(false)
const generating = ref(false)
const deciding = ref(false)
const rejectVisible = ref(false)
const rejectTarget = ref<AdPlan | null>(null)
const rejectRemark = ref('')

const canReview = computed(() => currentRole.value === 'admin')
const reviewRecords = computed(() => plans.value.filter((plan) => plan.decision !== 'pending'))

async function load() {
  loading.value = true
  try {
    plans.value = await api.adPlans.list(props.productId)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '投放建议加载失败')
  } finally {
    loading.value = false
  }
}

async function generate() {
  generating.value = true
  try {
    const created = await api.adPlans.generate(props.productId)
    plans.value = [created, ...plans.value]
    ElMessage.success('投放建议已生成（Mock，仅作决策参考）')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '生成失败')
  } finally {
    generating.value = false
  }
}

function replacePlan(updated: AdPlan) {
  const index = plans.value.findIndex((plan) => plan.id === updated.id)
  if (index >= 0) plans.value[index] = updated
}

async function decide(plan: AdPlan, payload: AdPlanDecisionPayload) {
  deciding.value = true
  try {
    const updated = await api.adPlans.decide(plan.id, payload)
    replacePlan(updated)
    ElMessage.success(payload.decision === 'approved' ? '已确认采纳' : '已驳回')
    return true
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '审批失败')
    return false
  } finally {
    deciding.value = false
  }
}

async function approve(plan: AdPlan) {
  try {
    await ElMessageBox.confirm(
      '确认采纳该投放建议？将记录当前角色与审批时间。仅记录决策，不会自动投放或扣费。',
      '确认采纳',
      { type: 'warning', confirmButtonText: '采纳', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  await decide(plan, { decision: 'approved', reviewer: currentRole.value })
}

function openReject(plan: AdPlan) {
  rejectTarget.value = plan
  rejectRemark.value = ''
  rejectVisible.value = true
}

async function submitReject() {
  const remark = rejectRemark.value.trim()
  if (!remark) {
    ElMessage.warning('驳回必须填写备注')
    return
  }
  if (!rejectTarget.value) return
  const ok = await decide(rejectTarget.value, {
    decision: 'rejected',
    reviewer: currentRole.value,
    remark,
  })
  if (ok) rejectVisible.value = false
}

function formatTime(value: string | null): string {
  return value ? value.replace('T', ' ').slice(0, 19) : '-'
}

watch(
  () => props.productId,
  () => {
    plans.value = []
    load()
  },
)

onMounted(load)
</script>

<template>
  <div v-loading="loading">
    <div class="panel-toolbar">
      <el-space wrap>
        <el-text type="info" size="small">
          只生成决策参考与人工审批记录，不调用任何广告平台接口、不自动扣费
        </el-text>
        <el-tag v-if="!canReview" type="info" size="small" effect="plain">
          当前角色：{{ ROLE_TEXT[currentRole] }}（不可审批）
        </el-tag>
      </el-space>
      <el-button size="small" type="primary" :loading="generating" @click="generate">
        生成投放建议
      </el-button>
    </div>

    <el-empty
      v-if="plans.length === 0 && !loading"
      description="还没有投放建议，点右上角生成"
      :image-size="80"
    />

    <el-space v-else direction="vertical" size="middle" fill>
      <el-card v-for="plan in plans" :key="plan.id" shadow="never">
        <template #header>
          <div class="plan-head">
            <el-space>
              <strong>建议 #{{ plan.id }}</strong>
              <el-tag :type="DECISION_TYPE[plan.decision]" size="small" effect="plain">
                {{ DECISION_TEXT[plan.decision] }}
              </el-tag>
            </el-space>
            <el-text type="info" size="small">{{ formatTime(plan.created_at) }}</el-text>
          </div>
        </template>

        <div class="plan-block">
          <span class="block-label">人群定向</span>
          <p class="block-text">{{ plan.audience }}</p>
        </div>
        <div class="plan-block">
          <span class="block-label">出价策略</span>
          <p class="block-text">{{ plan.bid_strategy }}</p>
        </div>
        <div class="plan-block">
          <span class="block-label">预算说明</span>
          <p class="block-text">{{ plan.budget_note }}</p>
        </div>
        <div class="plan-block">
          <span class="block-label">素材组合（仅已审核通过）</span>
          <div v-if="plan.material_combo.length > 0" class="combo">
            <div v-for="item in plan.material_combo" :key="item.asset_id" class="combo-item">
              <el-image
                :src="item.url"
                fit="cover"
                class="combo-thumb"
                :preview-src-list="[item.url]"
                preview-teleported
              />
              <div class="combo-meta">
                <el-tag size="small" effect="plain">{{ item.role }}</el-tag>
                <el-text type="info" size="small">素材 #{{ item.asset_id }}</el-text>
              </div>
            </div>
          </div>
          <el-text v-else type="warning" size="small">
            暂无已审核通过的素材，素材组合为空（可先在 B 区审核素材）
          </el-text>
        </div>

        <div v-if="plan.decision !== 'pending'" class="plan-review">
          <el-text size="small" type="info">
            审批人：{{ reviewerText(plan.reviewer) }} · 时间：{{ formatTime(plan.reviewed_at) }}
          </el-text>
          <el-text v-if="plan.remark" size="small" type="info">备注：{{ plan.remark }}</el-text>
        </div>

        <div v-else class="plan-actions">
          <el-text v-if="!canReview" type="info" size="small">
            仅运营主管（admin）可审批，可在顶部切换角色
          </el-text>
          <el-space v-else>
            <el-button size="small" type="success" :loading="deciding" @click="approve(plan)">
              确认采纳
            </el-button>
            <el-button size="small" type="danger" @click="openReject(plan)">驳回</el-button>
          </el-space>
        </div>
      </el-card>
    </el-space>

    <el-divider content-position="left">审批记录</el-divider>
    <el-table :data="reviewRecords" stripe empty-text="暂无审批记录">
      <el-table-column label="建议" width="90">
        <template #default="{ row }">#{{ row.id }}</template>
      </el-table-column>
      <el-table-column label="决策" width="110">
        <template #default="{ row }">
          <el-tag :type="DECISION_TYPE[row.decision as AdDecision]" size="small" effect="plain">
            {{ DECISION_TEXT[row.decision as AdDecision] }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="审批人" width="180">
        <template #default="{ row }">{{ reviewerText(row.reviewer) }}</template>
      </el-table-column>
      <el-table-column label="审批时间" width="190">
        <template #default="{ row }">{{ formatTime(row.reviewed_at) }}</template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="220" show-overflow-tooltip />
    </el-table>

    <el-dialog v-model="rejectVisible" title="驳回投放建议" width="480px" destroy-on-close>
      <el-form label-position="top">
        <el-form-item label="驳回备注（必填）" required>
          <el-input
            v-model="rejectRemark"
            type="textarea"
            :rows="3"
            maxlength="200"
            show-word-limit
            placeholder="请说明驳回原因，如：人群过宽 / 预算过高 / 素材未达标"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="rejectVisible = false">取消</el-button>
        <el-button
          type="danger"
          :loading="deciding"
          :disabled="!rejectRemark.trim()"
          @click="submitReject"
        >
          确认驳回
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<style scoped>
.panel-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 12px;
}

.plan-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.plan-block {
  margin-bottom: 10px;
}

.block-label {
  display: inline-block;
  min-width: 150px;
  color: var(--el-text-color-secondary);
  font-size: 13px;
}

.block-text {
  margin: 4px 0 0;
  line-height: 1.7;
}

.combo {
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
  margin-top: 8px;
}

.combo-item {
  width: 96px;
}

.combo-thumb {
  width: 96px;
  height: 128px;
  border-radius: 6px;
  background: var(--el-fill-color-light);
}

.combo-meta {
  display: flex;
  flex-direction: column;
  gap: 4px;
  margin-top: 4px;
}

.plan-review {
  display: flex;
  flex-direction: column;
  gap: 4px;
  padding-top: 8px;
  border-top: 1px dashed var(--el-border-color-lighter);
}

.plan-actions {
  display: flex;
  justify-content: flex-end;
  padding-top: 8px;
  border-top: 1px dashed var(--el-border-color-lighter);
}
</style>
