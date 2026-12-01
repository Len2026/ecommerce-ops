<script setup lang="ts">
import { ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'

import { api, type Asset, type AssetUpdatePayload, type ReviewStatus } from '../api/client'

defineProps<{ assets: Asset[] }>()
const emit = defineEmits<{ (e: 'changed'): void }>()

const REVIEW_TEXT: Record<ReviewStatus, string> = {
  pending: '待审核',
  approved: '已通过',
  rejected: '已驳回',
}
const REVIEW_TYPE: Record<ReviewStatus, 'info' | 'success' | 'danger'> = {
  pending: 'info',
  approved: 'success',
  rejected: 'danger',
}

const updatingId = ref<number | null>(null)

async function patch(asset: Asset, payload: AssetUpdatePayload, message: string) {
  updatingId.value = asset.id
  try {
    await api.assets.update(asset.id, payload)
    ElMessage.success(message)
    emit('changed')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '操作失败')
  } finally {
    updatingId.value = null
  }
}

function review(asset: Asset, status: ReviewStatus) {
  patch(asset, { review_status: status }, status === 'approved' ? '已通过审核' : '已驳回')
}

function onTagsChange(asset: Asset, value: unknown) {
  const tags = Array.isArray(value) ? value.map((item) => String(item)) : []
  patch(asset, { tags }, '标签已保存')
}

async function toggleArchive(asset: Asset) {
  if (!asset.is_archived) {
    try {
      await ElMessageBox.confirm('归档后素材仍保留审核结果，可随时取消归档。确认归档？', '归档确认', {
        type: 'warning',
        confirmButtonText: '归档',
        cancelButtonText: '取消',
      })
    } catch {
      return
    }
  }
  await patch(asset, { is_archived: !asset.is_archived }, asset.is_archived ? '已取消归档' : '已归档')
}
</script>

<template>
  <el-empty v-if="assets.length === 0" description="素材库为空，先在上方发起一个生成任务" />
  <el-row v-else :gutter="16">
    <el-col v-for="asset in assets" :key="asset.id" :xs="12" :sm="8" :md="6">
      <el-card
        v-loading="updatingId === asset.id"
        shadow="hover"
        class="asset-card"
        :class="{ 'is-archived': asset.is_archived }"
      >
        <el-image
          :src="asset.url"
          fit="cover"
          class="asset-image"
          :preview-src-list="[asset.url]"
          preview-teleported
          hide-on-click-modal
        />
        <div class="asset-meta">
          <el-space>
            <el-tag :type="REVIEW_TYPE[asset.review_status]" size="small" effect="plain">
              {{ REVIEW_TEXT[asset.review_status] }}
            </el-tag>
            <el-tag v-if="asset.is_archived" type="info" size="small" effect="plain">已归档</el-tag>
          </el-space>
          <el-text type="info" size="small">#{{ asset.id }}</el-text>
        </div>

        <el-select
          :model-value="asset.tags"
          multiple
          filterable
          allow-create
          default-first-option
          size="small"
          placeholder="打标（回车新增）"
          class="asset-tags"
          @change="onTagsChange(asset, $event)"
        />

        <div class="asset-actions">
          <el-button
            size="small"
            type="success"
            :disabled="asset.review_status === 'approved'"
            @click="review(asset, 'approved')"
          >
            通过
          </el-button>
          <el-button
            size="small"
            type="danger"
            :disabled="asset.review_status === 'rejected'"
            @click="review(asset, 'rejected')"
          >
            驳回
          </el-button>
          <el-button size="small" @click="toggleArchive(asset)">
            {{ asset.is_archived ? '取消归档' : '归档' }}
          </el-button>
        </div>
      </el-card>
    </el-col>
  </el-row>
</template>

<style scoped>
.asset-card {
  margin-bottom: 16px;
  transition: transform 0.25s ease, box-shadow 0.25s ease;
}

.asset-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 14px 32px rgba(0, 0, 0, 0.45), 0 0 0 1px rgba(255, 106, 0, 0.18) !important;
}

.asset-card.is-archived {
  opacity: 0.6;
}

.asset-image {
  width: 100%;
  height: 220px;
  border-radius: 10px;
  background: radial-gradient(circle at 30% 20%, rgba(255, 106, 0, 0.12), transparent 60%),
    var(--el-fill-color-light);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.05);
}

.asset-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin: 8px 0;
}

.asset-tags {
  width: 100%;
  margin-bottom: 8px;
}

.asset-actions {
  display: flex;
  gap: 4px;
  flex-wrap: wrap;
}
</style>
