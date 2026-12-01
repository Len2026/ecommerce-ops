<script setup lang="ts">
import { computed, ref } from 'vue'
import { ElMessage, type UploadFile } from 'element-plus'

import {
  api,
  type ImportCommitResult,
  type ImportPreview,
  type ImportType,
} from '../api/client'

const TYPES: { value: ImportType; label: string; hint: string }[] = [
  {
    value: 'product',
    label: '商品导入',
    hint: '需先有店铺，列：店铺ID、商品名称、品类、售价、主推SKU说明、状态',
  },
  {
    value: 'sku',
    label: 'SKU 库存导入',
    hint: '需先有商品，列：商品ID、规格名称、库存、库存预警阈值、售价',
  },
  {
    value: 'metric',
    label: '经营数据导入',
    hint: '列：商品ID、周期说明、GMV、曝光、点击、转化、ROI、目标GMV、目标CTR、目标CVR',
  },
]

const HEADERS: Record<ImportType, string[]> = {
  product: ['店铺ID', '商品名称', '品类', '售价', '主推SKU说明', '状态'],
  sku: ['商品ID', '规格名称', '库存', '库存预警阈值', '售价'],
  metric: ['商品ID', '周期说明', 'GMV', '曝光', '点击', '转化', 'ROI', '目标GMV', '目标CTR', '目标CVR'],
}

const activeType = ref<ImportType>('product')
const file = ref<File | null>(null)
const fileName = ref('')
const previewData = ref<ImportPreview | null>(null)
const commitResult = ref<ImportCommitResult | null>(null)
const parsing = ref(false)
const committing = ref(false)

const currentType = computed(() => TYPES.find((item) => item.value === activeType.value)!)
const columns = computed(() => HEADERS[activeType.value])

function onTypeChange() {
  file.value = null
  fileName.value = ''
  previewData.value = null
  commitResult.value = null
}

function onFileChange(uploadFile: UploadFile) {
  file.value = uploadFile.raw ?? null
  fileName.value = uploadFile.name
  previewData.value = null
  commitResult.value = null
}

async function parsePreview() {
  if (!file.value) {
    ElMessage.warning('请先选择 .csv 文件')
    return
  }
  parsing.value = true
  try {
    previewData.value = await api.imports.preview(activeType.value, file.value)
    commitResult.value = null
    ElMessage.success(
      `解析完成：可导入 ${previewData.value.valid_count} 行，错误 ${previewData.value.error_count} 行`,
    )
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '解析失败')
  } finally {
    parsing.value = false
  }
}

async function confirmImport() {
  if (!file.value || !previewData.value) {
    ElMessage.warning('请先解析预览')
    return
  }
  if (previewData.value.valid_count === 0) {
    ElMessage.warning('没有可导入的行，请先修正错误行')
    return
  }
  committing.value = true
  try {
    commitResult.value = await api.imports.commit(activeType.value, file.value)
    ElMessage.success(
      `导入完成：成功 ${commitResult.value.created} 行，跳过 ${commitResult.value.skipped} 行`,
    )
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '导入失败')
  } finally {
    committing.value = false
  }
}

function fmtCell(value: string | undefined): string {
  return value === undefined || value === '' ? '-' : value
}
</script>

<template>
  <el-space direction="vertical" size="large" fill>
    <el-card shadow="never">
      <template #header>
        <div class="section-head">
          <span>批量导入</span>
          <el-text type="info" size="small">
            支持 .csv（UTF-8）与 .xlsx（读第一个工作表）；错误行会跳过并逐行报告
          </el-text>
        </div>
      </template>

      <el-tabs v-model="activeType" @tab-change="onTypeChange">
        <el-tab-pane v-for="item in TYPES" :key="item.value" :label="item.label" :name="item.value" />
      </el-tabs>

      <el-alert
        type="info"
        :closable="false"
        show-icon
        :title="`${currentType.label}字段说明`"
        :description="currentType.hint"
      />

      <div class="import-actions">
        <el-button
          tag="a"
          :href="api.imports.templateUrl(activeType)"
          download
          size="small"
        >
          下载 CSV 模板
        </el-button>
        <el-upload
          :key="activeType"
          :auto-upload="false"
          :limit="1"
          accept=".csv,.xlsx"
          :on-change="onFileChange"
          drag
          class="uploader"
        >
          <div class="upload-text">把 .csv / .xlsx 拖到这里，或点击选择文件</div>
        </el-upload>
        <el-space>
          <el-text v-if="fileName" type="info" size="small">已选：{{ fileName }}</el-text>
          <el-button size="small" type="primary" :loading="parsing" @click="parsePreview">
            解析预览
          </el-button>
          <el-button
            size="small"
            type="success"
            :loading="committing"
            :disabled="!previewData || previewData.valid_count === 0"
            @click="confirmImport"
          >
            确认导入
          </el-button>
        </el-space>
      </div>
    </el-card>

    <el-card v-if="previewData" shadow="never">
      <template #header>
        <div class="section-head">
          <span>解析预览</span>
          <el-space>
            <el-tag size="small">总行数 {{ previewData.total }}</el-tag>
            <el-tag size="small" type="success">可导入 {{ previewData.valid_count }}</el-tag>
            <el-tag size="small" type="danger">错误 {{ previewData.error_count }}</el-tag>
          </el-space>
        </div>
      </template>
      <el-table :data="previewData.rows" stripe max-height="420">
        <el-table-column prop="row" label="行号" width="80" />
        <el-table-column label="校验" width="100">
          <template #default="{ row }">
            <el-tag :type="row.valid ? 'success' : 'danger'" size="small" effect="plain">
              {{ row.valid ? '通过' : '错误' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="错误原因" min-width="240">
          <template #default="{ row }">
            <el-text v-if="row.errors.length === 0" type="info" size="small">-</el-text>
            <div v-else>
              <div v-for="(reason, index) in row.errors" :key="index" class="error-line">
                {{ reason }}
              </div>
            </div>
          </template>
        </el-table-column>
        <el-table-column
          v-for="column in columns"
          :key="column"
          :label="column"
          min-width="120"
          show-overflow-tooltip
        >
          <template #default="{ row }">{{ fmtCell(row.values[column]) }}</template>
        </el-table-column>
      </el-table>
      <el-text type="info" size="small">
        预览不落库；点击「确认导入」后才会写入，错误行自动跳过。
      </el-text>
    </el-card>

    <el-card v-if="commitResult" shadow="never">
      <template #header>
        <div class="section-head">
          <span>导入结果</span>
          <el-space>
            <el-tag type="success" size="small">成功 {{ commitResult.created }}</el-tag>
            <el-tag type="warning" size="small">跳过 {{ commitResult.skipped }}</el-tag>
          </el-space>
        </div>
      </template>
      <el-table v-if="commitResult.errors.length > 0" :data="commitResult.errors" stripe>
        <el-table-column prop="row" label="行号" width="90" />
        <el-table-column label="跳过原因" min-width="300">
          <template #default="{ row }">{{ row.reasons.join('；') }}</template>
        </el-table-column>
      </el-table>
      <el-text v-else type="success" size="small">全部行导入成功。</el-text>
    </el-card>
  </el-space>
</template>

<style scoped>
.section-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.import-actions {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin-top: 12px;
}

.uploader {
  max-width: 520px;
}

.upload-text {
  color: var(--el-text-color-secondary);
  font-size: 13px;
  padding: 16px 0;
}

.error-line {
  color: var(--el-color-danger);
  font-size: 12px;
  line-height: 1.6;
}
</style>
