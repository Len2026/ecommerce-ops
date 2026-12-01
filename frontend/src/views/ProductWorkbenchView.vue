<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import { api, type ProductDetail, type Shop } from '../api/client'
import AdPlanPanel from '../components/AdPlanPanel.vue'
import AssetWorkshop from '../components/AssetWorkshop.vue'
import CompetitorPanel from '../components/CompetitorPanel.vue'
import CreativeWorkshop from '../components/CreativeWorkshop.vue'
import DiagnosisBoard from '../components/DiagnosisBoard.vue'
import PlatformMappingPanel from '../components/PlatformMappingPanel.vue'
import ProductFormDialog from '../components/ProductFormDialog.vue'
import ProductProfileCard from '../components/ProductProfileCard.vue'
import ReviewPanel from '../components/ReviewPanel.vue'
import SkuPanel from '../components/SkuPanel.vue'
import StockMovementPanel from '../components/StockMovementPanel.vue'
import { PRODUCT_STATUS_TEXT } from '../utils/format'

const route = useRoute()
const router = useRouter()

const productId = computed(() => Number(route.params.id))
const product = ref<ProductDetail | null>(null)
const shops = ref<Shop[]>([])
const loading = ref(false)
const editVisible = ref(false)
// 复盘行动项转入诊断后，通过 key 强制重挂载诊断看板以刷新列表
const diagnosisVersion = ref(0)

function onDiagnosisCreated() {
  diagnosisVersion.value += 1
}

async function loadProduct() {
  loading.value = true
  try {
    product.value = await api.products.detail(productId.value)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '商品加载失败')
  } finally {
    loading.value = false
  }
}

async function loadShops() {
  try {
    shops.value = await api.shops.list()
  } catch {
    /* 店铺列表只用于编辑弹窗，失败不阻塞页面 */
  }
}

onMounted(async () => {
  await Promise.all([loadProduct(), loadShops()])
})
</script>

<template>
  <el-space direction="vertical" size="large" fill>
    <el-card shadow="never">
      <el-page-header content="商品工作台" @back="router.push('/')">
        <template #extra>
          <el-space v-if="product">
            <span
              class="status-pill"
              :class="product.status === 'on_sale' ? 'is-live' : 'is-paused'"
            >
              <i class="status-dot" />
              {{ PRODUCT_STATUS_TEXT[product.status] ?? product.status }}
            </span>
            <el-text type="info" size="small">{{ product.shop_name }}</el-text>
          </el-space>
        </template>
      </el-page-header>
      <div v-if="product" class="product-title">{{ product.name }}</div>
      <el-text v-else-if="!loading" type="danger">商品不存在或已被删除</el-text>
    </el-card>

    <el-card v-loading="loading" shadow="never">
      <template #header><span>A 区 · 商品档案</span></template>
      <ProductProfileCard v-if="product" :product="product" @edit="editVisible = true" />
    </el-card>

    <el-card shadow="never">
      <template #header><span>A 区 · SKU 与库存</span></template>
      <SkuPanel
        v-if="product"
        :product-id="product.id"
        :skus="product.skus"
        @changed="loadProduct"
      />
    </el-card>

    <el-card shadow="never">
      <template #header><span>A 区 · 库存流水与平台映射</span></template>
      <el-row v-if="product" :gutter="24">
        <el-col :xs="24" :lg="12">
          <StockMovementPanel :skus="product.skus" />
        </el-col>
        <el-col :xs="24" :lg="12">
          <PlatformMappingPanel :skus="product.skus" />
        </el-col>
      </el-row>
    </el-card>

    <el-card shadow="never">
      <template #header><span>A 区 · 竞品对比</span></template>
      <CompetitorPanel
        v-if="product"
        :product-id="product.id"
        :competitors="product.competitors"
        @changed="loadProduct"
      />
    </el-card>

    <el-card shadow="never">
      <template #header><span>A 区 · 智能诊断</span></template>
      <DiagnosisBoard v-if="product" :key="diagnosisVersion" :product-id="product.id" />
    </el-card>

    <el-card shadow="never">
      <template #header><span>B 区 · 创意方案与脚本</span></template>
      <CreativeWorkshop v-if="product" :product-id="product.id" />
    </el-card>

    <el-card shadow="never">
      <template #header><span>B 区 · 素材任务与素材库</span></template>
      <AssetWorkshop v-if="product" :product-id="product.id" />
    </el-card>

    <el-card shadow="never">
      <template #header><span>C 区 · 投放建议与审批</span></template>
      <AdPlanPanel v-if="product" :product-id="product.id" />
    </el-card>

    <el-card shadow="never">
      <template #header><span>C 区 · 经营回填与复盘</span></template>
      <ReviewPanel v-if="product" :product-id="product.id" @diagnosis-created="onDiagnosisCreated" />
    </el-card>

    <el-alert
      type="info"
      :closable="false"
      show-icon
      title="后续里程碑"
      description="批量导入与系统配置页在 M7 开放。"
    />

    <ProductFormDialog
      v-if="product"
      v-model="editVisible"
      :shops="shops"
      :product="product"
      @saved="loadProduct"
    />
  </el-space>
</template>

<style scoped>
.product-title {
  margin-top: 12px;
  font-size: 20px;
  font-weight: 600;
}
</style>
