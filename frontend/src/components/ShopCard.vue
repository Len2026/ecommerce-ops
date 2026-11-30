<script setup lang="ts">
import type { Shop } from '../api/client'

defineProps<{ shop: Shop; active?: boolean }>()

const emit = defineEmits<{
  (e: 'select', shop: Shop): void
  (e: 'edit', shop: Shop): void
  (e: 'remove', shop: Shop): void
}>()
</script>

<template>
  <el-card
    shadow="hover"
    :class="['shop-card', { 'is-active': active }]"
    @click="emit('select', shop)"
  >
    <div class="shop-head">
      <span class="shop-name">{{ shop.name }}</span>
      <el-tag size="small" effect="plain">{{ shop.platform }}</el-tag>
    </div>
    <div class="shop-meta">
      <el-text type="info" size="small">商品数 {{ shop.product_count }}</el-text>
      <div>
        <el-button link type="primary" size="small" @click.stop="emit('edit', shop)">编辑</el-button>
        <el-button link type="danger" size="small" @click.stop="emit('remove', shop)">删除</el-button>
      </div>
    </div>
  </el-card>
</template>

<style scoped>
.shop-card {
  cursor: pointer;
}

.shop-card.is-active {
  border-color: var(--el-color-primary);
}

.shop-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
}

.shop-name {
  font-weight: 600;
}

.shop-meta {
  display: flex;
  align-items: center;
  justify-content: space-between;
}
</style>
