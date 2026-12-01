<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'

import { getUser } from '../auth/session'

import {
  api,
  type AppSettings,
  type PlatformCredential,
  type ProviderSettings,
  type Shop,
} from '../api/client'

const PROVIDERS: { key: 'llm' | 'image' | 'video'; title: string; tip: string }[] = [
  { key: 'llm', title: 'LLM 接口占位', tip: '诊断 / 创意 / 投放 / 复盘生成（一期 Mock，不真调用）' },
  { key: 'image', title: '生图接口占位', tip: '素材任务图片生成（一期占位图）' },
  { key: 'video', title: '生视频接口占位', tip: '素材任务视频生成（一期占位图）' },
]

const defaultProvider = (): ProviderSettings => ({
  name: '',
  base_url: '',
  model: '',
  timeout: 30,
  retry: 2,
})

const settings = reactive<AppSettings>({
  llm: defaultProvider(),
  image: defaultProvider(),
  video: defaultProvider(),
  queue: { concurrency: 2, timeout_seconds: 60, max_retry: 3 },
})

const canEdit = computed(() => getUser()?.role === 'admin')

const shops = ref<Shop[]>([])
const platforms = ref<PlatformCredential[]>([])
const loading = ref(false)
const saving = ref(false)
const savingPlatform = ref(false)

const platformForm = reactive({
  shop_id: 0,
  auth_label: '',
  masked_status: '未接入' as '未接入' | '已接入（脱敏）',
})

async function load() {
  loading.value = true
  try {
    const [settingsData, shopList, platformList] = await Promise.all([
      api.settings.get(),
      api.shops.list(),
      api.settings.platforms(),
    ])
    applySettings(settingsData)
    shops.value = shopList
    platforms.value = platformList
    if (!platformForm.shop_id) platformForm.shop_id = shopList[0]?.id ?? 0
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '配置加载失败')
  } finally {
    loading.value = false
  }
}

function applySettings(data: AppSettings) {
  Object.assign(settings.llm, data.llm)
  Object.assign(settings.image, data.image)
  Object.assign(settings.video, data.video)
  Object.assign(settings.queue, data.queue)
}

async function saveSettings() {
  saving.value = true
  try {
    const saved = await api.settings.save({
      llm: { ...settings.llm },
      image: { ...settings.image },
      video: { ...settings.video },
      queue: { ...settings.queue },
    })
    applySettings(saved)
    ElMessage.success('配置已保存（仅本地占位，不调用真实接口）')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '保存失败')
  } finally {
    saving.value = false
  }
}

async function savePlatform() {
  if (!platformForm.shop_id) {
    ElMessage.warning('请先选择店铺')
    return
  }
  if (!platformForm.auth_label.trim()) {
    ElMessage.warning('请填写接入标识（如店铺 ID / 账号昵称），不要填密码或 Cookie')
    return
  }
  savingPlatform.value = true
  try {
    const saved = await api.settings.savePlatform({
      shop_id: platformForm.shop_id,
      auth_label: platformForm.auth_label.trim(),
      masked_status: platformForm.masked_status,
    })
    const index = platforms.value.findIndex((item) => item.shop_id === saved.shop_id)
    if (index >= 0) platforms.value[index] = saved
    else platforms.value.push(saved)
    platformForm.auth_label = ''
    ElMessage.success('授权占位已保存（仅存脱敏标识）')
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '保存失败')
  } finally {
    savingPlatform.value = false
  }
}

function formatTime(value: string): string {
  return value ? value.replace('T', ' ').slice(0, 19) : '-'
}

onMounted(load)
</script>

<template>
  <el-space direction="vertical" size="large" fill v-loading="loading">
    <el-card shadow="never">
      <template #header>
        <div class="section-head">
          <span>模型接口参数（占位）</span>
          <el-button
            size="small"
            type="primary"
            :loading="saving"
            :disabled="!canEdit"
            @click="saveSettings"
          >
            保存配置
          </el-button>
        </div>
      </template>
      <el-alert
        v-if="!canEdit"
        type="warning"
        :closable="false"
        show-icon
        title="仅运营主管可保存配置"
        description="当前账号为运营人员，可查看但不能修改系统配置。"
      />
      <el-row :gutter="16">
        <el-col v-for="provider in PROVIDERS" :key="provider.key" :xs="24" :md="8">
          <el-card shadow="never" class="provider-card">
            <template #header>
              <div class="provider-head">
                <span>{{ provider.title }}</span>
                <el-tag size="small" type="info" effect="plain">占位</el-tag>
              </div>
            </template>
            <el-form label-width="86px" size="small">
              <el-form-item label="名称">
                <el-input v-model="settings[provider.key].name" maxlength="64" />
              </el-form-item>
              <el-form-item label="base_url">
                <el-input v-model="settings[provider.key].base_url" maxlength="255" placeholder="https://" />
              </el-form-item>
              <el-form-item label="model">
                <el-input v-model="settings[provider.key].model" maxlength="128" />
              </el-form-item>
              <el-form-item label="超时(秒)">
                <el-input-number v-model="settings[provider.key].timeout" :min="0" :max="3600" />
              </el-form-item>
              <el-form-item label="重试次数">
                <el-input-number v-model="settings[provider.key].retry" :min="0" :max="10" />
              </el-form-item>
            </el-form>
            <el-text type="info" size="small">{{ provider.tip }}</el-text>
          </el-card>
        </el-col>
      </el-row>

      <el-card shadow="never" class="queue-card">
        <template #header><span>任务队列参数</span></template>
        <el-form label-width="110px" size="small" class="queue-form">
          <el-form-item label="并发数">
            <el-input-number v-model="settings.queue.concurrency" :min="1" :max="16" />
            <el-text type="info" size="small">保存后重启后端生效</el-text>
          </el-form-item>
          <el-form-item label="超时秒数">
            <el-input-number v-model="settings.queue.timeout_seconds" :min="1" :max="3600" />
            <el-text type="info" size="small">超时检测与演示超时使用该值</el-text>
          </el-form-item>
          <el-form-item label="最大重试次数">
            <el-input-number v-model="settings.queue.max_retry" :min="0" :max="10" />
            <el-text type="info" size="small">超过后重试接口返回 409</el-text>
          </el-form-item>
        </el-form>
      </el-card>
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div class="section-head">
          <span>平台授权占位</span>
          <el-tag size="small" type="warning" effect="plain">不保存密码 / Cookie</el-tag>
        </div>
      </template>

      <el-alert
        type="warning"
        :closable="false"
        show-icon
        title="合规红线"
        description="只保存接入标识与脱敏状态，严禁录入平台密码、Cookie 或任何密钥；列表中的标识已脱敏展示。"
      />

      <el-form :inline="true" size="small" class="platform-form">
        <el-form-item label="店铺">
          <el-select v-model="platformForm.shop_id" style="width: 170px" placeholder="选择店铺">
            <el-option
              v-for="shop in shops"
              :key="shop.id"
              :label="`${shop.name}（${shop.platform}）`"
              :value="shop.id"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="接入标识">
          <el-input
            v-model="platformForm.auth_label"
            maxlength="64"
            style="width: 200px"
            placeholder="如店铺ID / 账号昵称"
          />
        </el-form-item>
        <el-form-item label="脱敏状态">
          <el-select v-model="platformForm.masked_status" style="width: 150px">
            <el-option label="未接入" value="未接入" />
            <el-option label="已接入（脱敏）" value="已接入（脱敏）" />
          </el-select>
        </el-form-item>
        <el-form-item>
          <el-button
            type="primary"
            :loading="savingPlatform"
            :disabled="!canEdit"
            @click="savePlatform"
          >
            保存占位
          </el-button>
        </el-form-item>
      </el-form>

      <el-table :data="platforms" stripe empty-text="暂无平台授权占位">
        <el-table-column prop="shop_name" label="店铺" min-width="150" />
        <el-table-column prop="platform" label="平台" width="110" />
        <el-table-column prop="auth_label_masked" label="接入标识（脱敏）" min-width="170" />
        <el-table-column prop="masked_status" label="脱敏状态" width="140" />
        <el-table-column label="创建时间" width="190">
          <template #default="{ row }">{{ formatTime(row.created_at) }}</template>
        </el-table-column>
      </el-table>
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

.provider-card {
  margin-bottom: 16px;
}

.provider-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.queue-card {
  margin-top: 8px;
}

.queue-form :deep(.el-form-item) {
  margin-bottom: 8px;
}

.platform-form {
  margin-top: 12px;
}
</style>
