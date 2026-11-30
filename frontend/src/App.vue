<script setup lang="ts">
import { RouterView } from 'vue-router'

import RoleSwitch from './components/RoleSwitch.vue'
</script>

<template>
  <el-container class="app-shell">
    <el-header class="app-header">
      <span class="app-title">电商运营助手</span>
      <el-tag type="info" effect="plain">M5 · 投放与审批</el-tag>
      <div class="app-spacer" />
      <RoleSwitch />
    </el-header>
    <el-main>
      <RouterView />
    </el-main>
  </el-container>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
}

.app-header {
  display: flex;
  align-items: center;
  gap: 12px;
  border-bottom: 1px solid var(--el-border-color-light);
  background: var(--el-bg-color);
}

.app-spacer {
  flex: 1;
}

.app-title {
  font-size: 16px;
  font-weight: 600;
}
</style>
