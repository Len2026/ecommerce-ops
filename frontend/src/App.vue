<script setup lang="ts">
import { computed } from 'vue'
import { RouterView, useRoute } from 'vue-router'

import RoleSwitch from './components/RoleSwitch.vue'

const route = useRoute()
const activeMenu = computed(() => (route.path.startsWith('/products') ? '/' : route.path))
</script>

<template>
  <el-container class="app-shell">
    <el-header class="app-header">
      <span class="app-title">电商运营助手</span>
      <el-tag type="info" effect="plain">M7 · MVP</el-tag>
      <el-menu
        :default-active="activeMenu"
        mode="horizontal"
        :ellipsis="false"
        router
        class="app-nav"
      >
        <el-menu-item index="/">运营大盘</el-menu-item>
        <el-menu-item index="/import">批量导入</el-menu-item>
        <el-menu-item index="/settings">系统配置</el-menu-item>
      </el-menu>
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

.app-nav {
  border-bottom: none;
}

.app-spacer {
  flex: 1;
}

.app-title {
  font-size: 16px;
  font-weight: 600;
}
</style>
