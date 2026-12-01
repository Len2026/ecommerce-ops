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
      <div class="brand">
        <span class="brand-mark">OPS</span>
        <span class="app-title">电商运营助手</span>
        <span class="brand-sub">COMMERCE COCKPIT</span>
      </div>
      <el-tag class="version-tag" effect="plain">M12</el-tag>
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
        <div class="user-capsule" :class="{ 'is-admin': user.role === 'admin' }">
          <span class="user-avatar">{{ user.display_name.slice(0, 1) }}</span>
          <span class="user-meta">
            <span class="user-name">{{ user.display_name }}</span>
            <span class="user-role">{{ roleText }}</span>
          </span>
        </div>
        <el-button size="small" class="logout-button" @click="logout">退出登录</el-button>
      </el-space>
    </el-header>
    <el-main class="app-main">
      <RouterView />
    </el-main>
  </el-container>
</template>

<style scoped>
.app-shell {
  min-height: 100vh;
}

.app-header {
  position: relative;
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 0 24px;
  height: 64px;
  background: rgba(11, 18, 32, 0.86);
  backdrop-filter: blur(14px);
  border-bottom: 1px solid var(--cockpit-line);
}

.app-header::after {
  content: '';
  position: absolute;
  left: 24px;
  right: 24px;
  bottom: -1px;
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(255, 106, 0, 0.8), rgba(255, 138, 0, 0.35), transparent);
  opacity: 0.75;
}

.brand {
  display: flex;
  align-items: baseline;
  gap: 8px;
}

.brand-mark {
  font-size: 10px;
  letter-spacing: 1.5px;
  color: var(--cockpit-primary);
  border: 1px solid rgba(255, 106, 0, 0.45);
  border-radius: 6px;
  padding: 2px 6px;
  background: rgba(255, 106, 0, 0.1);
}

.app-title {
  font-size: 18px;
  font-weight: 800;
  letter-spacing: 0.4px;
  background: var(--cockpit-gradient);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
  text-shadow: 0 0 22px rgba(255, 106, 0, 0.25);
}

.brand-sub {
  font-size: 10px;
  letter-spacing: 2px;
  color: var(--cockpit-muted);
}

.version-tag {
  border-color: var(--cockpit-line-strong);
  color: var(--cockpit-muted);
  background: rgba(255, 255, 255, 0.03);
}

.app-nav {
  border-bottom: none !important;
}

.app-spacer {
  flex: 1;
}

.user-capsule {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 4px 12px 4px 4px;
  border-radius: 999px;
  border: 1px solid var(--cockpit-line-strong);
  background: rgba(255, 255, 255, 0.04);
}

.user-capsule.is-admin {
  border-color: rgba(255, 106, 0, 0.45);
  background: rgba(255, 106, 0, 0.1);
  box-shadow: 0 0 14px rgba(255, 106, 0, 0.18);
}

.user-avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 12px;
  font-weight: 700;
  color: #fff;
  background: var(--cockpit-gradient);
}

.user-meta {
  display: flex;
  flex-direction: column;
  line-height: 1.15;
}

.user-name {
  font-size: 12px;
  font-weight: 600;
  color: var(--cockpit-text);
}

.user-role {
  font-size: 10px;
  color: var(--cockpit-muted);
}

.logout-button {
  border-color: var(--cockpit-line-strong);
  color: var(--cockpit-text-soft);
  background: transparent;
}

.app-main {
  padding: 20px 24px 32px;
}
</style>
