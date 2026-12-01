<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { RouterView, useRoute, useRouter } from 'vue-router'
import { ElMessageBox } from 'element-plus'

import { clearSession, getUser, type AuthUser } from './auth/session'

const route = useRoute()
const router = useRouter()
const user = ref<AuthUser | null>(getUser())

const isLogin = computed(() => route.path === '/login')
const activeMenu = computed(() => (route.path.startsWith('/products') ? '/' : route.path))
const roleText = computed(() => (user.value?.role === 'admin' ? '运营主管' : '运营人员'))

watch(
  () => route.fullPath,
  () => {
    user.value = getUser()
  },
)

async function logout() {
  try {
    await ElMessageBox.confirm('确认退出登录？', '退出登录', {
      type: 'warning',
      confirmButtonText: '退出',
      cancelButtonText: '取消',
    })
  } catch {
    return
  }
  clearSession()
  user.value = null
  await router.push('/login')
}
</script>

<template>
  <el-container class="app-shell">
    <el-header class="app-header">
      <span class="app-title">电商运营助手</span>
      <el-tag type="info" effect="plain">M10 · 登录鉴权</el-tag>
      <template v-if="!isLogin">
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
      </template>
      <div class="app-spacer" />
      <el-space v-if="!isLogin && user">
        <el-tag :type="user.role === 'admin' ? 'warning' : 'info'" size="small" effect="plain">
          {{ user.display_name }}（{{ roleText }}）
        </el-tag>
        <el-button size="small" @click="logout">退出登录</el-button>
      </el-space>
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
