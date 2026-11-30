<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'

import {
  api,
  type Health,
  type MetricTrendPoint,
  type Overview,
  type Product,
  type Shop,
  type StockAlert,
} from '../api/client'
import MetricTrendChart from '../components/MetricTrendChart.vue'
import OverviewStats from '../components/OverviewStats.vue'
import ProductFormDialog from '../components/ProductFormDialog.vue'
import ShopCard from '../components/ShopCard.vue'
import ShopFormDialog from '../components/ShopFormDialog.vue'
import StockAlertList from '../components/StockAlertList.vue'
import { formatMoney, PRODUCT_STATUS_TEXT } from '../utils/format'

const router = useRouter()

const health = ref<Health | null>(null)
const overview = ref<Overview | null>(null)
const shops = ref<Shop[]>([])
const products = ref<Product[]>([])
const alerts = ref<StockAlert[]>([])
const trends = ref<MetricTrendPoint[]>([])
const loading = ref(false)

const keyword = ref('')
const statusFilter = ref('')
const activeShopId = ref<number | undefined>(undefined)

const shopDialogVisible = ref(false)
const editingShop = ref<Shop | null>(null)
const productDialogVisible = ref(false)
const editingProduct = ref<Product | null>(null)

const activeShop = computed(() => shops.value.find((shop) => shop.id === activeShopId.value) ?? null)

async function loadProducts() {
  try {
    products.value = await api.products.list({
      keyword: keyword.value.trim() || undefined,
      status: statusFilter.value || undefined,
      shop_id: activeShopId.value,
    })
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '商品加载失败')
  }
}

async function loadAll() {
  loading.value = true
  try {
    const [healthData, overviewData, shopList, alertList, trendList] = await Promise.all([
      api.health().catch(() => null),
      api.overview(),
      api.shops.list(),
      api.stockAlerts(),
      api.dashboardTrends(12),
    ])
    health.value = healthData
    overview.value = overviewData
    shops.value = shopList
    alerts.value = alertList
    trends.value = trendList
    await loadProducts()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '数据加载失败，请确认后端已启动')
  } finally {
    loading.value = false
  }
}

function clearShopFilter() {
  activeShopId.value = undefined
  loadProducts()
}

function selectShop(shop: Shop) {
  activeShopId.value = activeShopId.value === shop.id ? undefined : shop.id
  loadProducts()
}

function openCreateShop() {
  editingShop.value = null
  shopDialogVisible.value = true
}

function openEditShop(shop: Shop) {
  editingShop.value = shop
  shopDialogVisible.value = true
}

async function removeShop(shop: Shop) {
  try {
    await ElMessageBox.confirm(`确认删除店铺「${shop.name}」？`, '删除确认', {
      type: 'warning',
      confirmButtonText: '删除',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  try {
    await api.shops.remove(shop.id)
    ElMessage.success('店铺已删除')
    if (activeShopId.value === shop.id) activeShopId.value = undefined
    await loadAll()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '删除失败')
  }
}

function openCreateProduct() {
  if (shops.value.length === 0) {
    ElMessage.warning('请先创建店铺')
    return
  }
  editingProduct.value = null
  productDialogVisible.value = true
}

function openEditProduct(product: Product) {
  editingProduct.value = product
  productDialogVisible.value = true
}

async function removeProduct(product: Product) {
  try {
    await ElMessageBox.confirm(
      `确认删除商品「${product.name}」？其 SKU 与竞品会一并删除。`,
      '删除确认',
      { type: 'warning', confirmButtonText: '删除', cancelButtonText: '取消' },
    )
  } catch {
    return
  }
  try {
    await api.products.remove(product.id)
    ElMessage.success('商品已删除')
    await loadAll()
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '删除失败')
  }
}

function goWorkbench(productId: number) {
  router.push(`/products/${productId}`)
}

function goImport() {
  ElMessage.info('批量导入在 M7 实现，本期请先手工录入')
}

onMounted(loadAll)
</script>

<template>
  <el-space direction="vertical" size="large" fill>
    <el-card shadow="never">
      <template #header>
        <div class="section-head">
          <span>运营大盘</span>
          <div class="head-actions">
            <el-tag :type="health ? 'success' : 'danger'" effect="plain" size="small">
              {{ health ? '后端正常' : '后端未连接' }}
            </el-tag>
            <el-button size="small" :loading="loading" @click="loadAll">刷新</el-button>
            <el-button size="small" @click="openCreateShop">新建店铺</el-button>
            <el-button size="small" type="primary" @click="openCreateProduct">新建商品</el-button>
            <el-button size="small" :disabled="true" @click="goImport">批量导入（M7）</el-button>
          </div>
        </div>
      </template>
      <OverviewStats :overview="overview" :loading="loading" />
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div class="section-head">
          <span>经营指标走势</span>
          <el-text type="info" size="small">来自已回填的周期经营数据（最近 12 条）</el-text>
        </div>
      </template>
      <MetricTrendChart :points="trends" />
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div class="section-head">
          <span>店铺</span>
          <el-text type="info" size="small">点击卡片可筛选该店铺商品</el-text>
        </div>
      </template>
      <el-empty v-if="shops.length === 0 && !loading" description="还没有店铺，先新建一个" />
      <el-row v-else :gutter="16">
        <el-col v-for="shop in shops" :key="shop.id" :xs="24" :sm="12" :md="8" :lg="6">
          <div class="shop-cell">
            <ShopCard
              :shop="shop"
              :active="activeShopId === shop.id"
              @select="selectShop"
              @edit="openEditShop"
              @remove="removeShop"
            />
          </div>
        </el-col>
      </el-row>
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div class="section-head">
          <span>商品</span>
          <div class="head-actions">
            <el-input
              v-model="keyword"
              placeholder="搜索商品名称"
              clearable
              size="small"
              style="width: 200px"
              @keyup.enter="loadProducts"
              @clear="loadProducts"
            />
            <el-select
              v-model="statusFilter"
              placeholder="全部状态"
              clearable
              size="small"
              style="width: 130px"
              @change="loadProducts"
            >
              <el-option label="在售" value="on_sale" />
              <el-option label="暂停" value="paused" />
            </el-select>
            <el-button size="small" @click="loadProducts">搜索</el-button>
            <el-tag v-if="activeShop" closable size="small" @close="clearShopFilter">
              店铺：{{ activeShop.name }}
            </el-tag>
          </div>
        </div>
      </template>

      <el-table v-loading="loading" :data="products" stripe empty-text="没有匹配的商品">
        <el-table-column prop="name" label="商品名称" min-width="170" />
        <el-table-column prop="shop_name" label="所属店铺" min-width="140" />
        <el-table-column prop="category" label="品类" width="110" />
        <el-table-column label="售价" width="120">
          <template #default="{ row }">{{ formatMoney(row.price) }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'on_sale' ? 'success' : 'info'" effect="plain">
              {{ PRODUCT_STATUS_TEXT[row.status] ?? row.status }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="main_sku_note" label="主推 SKU 说明" min-width="200" show-overflow-tooltip />
        <el-table-column label="操作" width="190" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="goWorkbench(row.id)">
              工作台
            </el-button>
            <el-button link type="primary" size="small" @click="openEditProduct(row)">编辑</el-button>
            <el-button link type="danger" size="small" @click="removeProduct(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-card shadow="never">
      <template #header>
        <div class="section-head">
          <span>库存预警</span>
          <el-tag type="danger" effect="plain" size="small">{{ alerts.length }} 个 SKU 低于阈值</el-tag>
        </div>
      </template>
      <StockAlertList :alerts="alerts" :loading="loading" @go-product="goWorkbench" />
    </el-card>

    <ShopFormDialog v-model="shopDialogVisible" :shop="editingShop" @saved="loadAll" />
    <ProductFormDialog
      v-model="productDialogVisible"
      :shops="shops"
      :product="editingProduct"
      :default-shop-id="activeShopId"
      @saved="loadAll"
    />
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

.head-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.shop-cell {
  margin-bottom: 16px;
}
</style>
