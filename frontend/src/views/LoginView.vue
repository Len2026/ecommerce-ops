<script setup lang="ts">
import { reactive, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'

import { api } from '../api/client'
import { setSession } from '../auth/session'

const router = useRouter()
const route = useRoute()

const form = reactive({ username: '', password: '' })
const loading = ref(false)

async function submit() {
  const username = form.username.trim()
  if (!username || !form.password) {
    ElMessage.warning('请输入用户名和密码')
    return
  }
  loading.value = true
  try {
    const result = await api.auth.login({ username, password: form.password })
    setSession(result.access_token, result.user)
    ElMessage.success(`欢迎，${result.user.display_name}`)
    const redirect = typeof route.query.redirect === 'string' ? route.query.redirect : '/'
    await router.push(redirect.startsWith('/login') ? '/' : redirect)
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '登录失败')
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <div class="login-wrap">
    <el-card class="login-card" shadow="never">
      <template #header>
        <div class="login-head">
          <div>
            <span class="login-title">电商运营助手</span>
            <span class="login-sub">COMMERCE COCKPIT</span>
          </div>
          <el-tag type="info" effect="plain" size="small">登录</el-tag>
        </div>
      </template>

      <el-form label-position="top" @submit.prevent="submit">
        <el-form-item label="用户名">
          <el-input v-model="form.username" autocomplete="username" placeholder="operator / admin" />
        </el-form-item>
        <el-form-item label="密码">
          <el-input
            v-model="form.password"
            type="password"
            show-password
            autocomplete="current-password"
            placeholder="请输入密码"
            @keyup.enter="submit"
          />
        </el-form-item>
        <el-button type="primary" class="login-button" :loading="loading" @click="submit">
          登录
        </el-button>
      </el-form>

      <el-alert
        class="login-tip"
        type="info"
        :closable="false"
        show-icon
        title="演示账号"
        description="运营人员 operator / operator123；运营主管 admin / admin123"
      />
    </el-card>
  </div>
</template>

<style scoped>
.login-wrap {
  position: relative;
  min-height: calc(100vh - 104px);
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
}

.login-wrap::before {
  content: '';
  position: absolute;
  width: 620px;
  height: 620px;
  border-radius: 50%;
  background: radial-gradient(circle, rgba(255, 106, 0, 0.28), rgba(255, 106, 0, 0.06) 45%, transparent 70%);
  filter: blur(8px);
  top: 50%;
  left: 50%;
  transform: translate(-50%, -55%);
  pointer-events: none;
}

.login-wrap::after {
  content: '';
  position: absolute;
  inset: 0;
  background-image: linear-gradient(rgba(255, 255, 255, 0.03) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.03) 1px, transparent 1px);
  background-size: 44px 44px;
  mask-image: radial-gradient(circle at 50% 45%, rgba(0, 0, 0, 1), transparent 72%);
  pointer-events: none;
}

.login-card {
  position: relative;
  z-index: 1;
  width: 400px;
  border: 1px solid rgba(255, 106, 0, 0.35) !important;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.55), 0 0 32px rgba(255, 106, 0, 0.18),
    0 0 0 1px rgba(255, 255, 255, 0.04) inset !important;
  background: linear-gradient(165deg, rgba(255, 255, 255, 0.04), rgba(255, 255, 255, 0.01)),
    var(--cockpit-panel) !important;
}

.login-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.login-title {
  display: block;
  font-size: 20px;
  font-weight: 800;
  letter-spacing: 0.4px;
  background: var(--cockpit-gradient);
  -webkit-background-clip: text;
  background-clip: text;
  color: transparent;
}

.login-sub {
  display: block;
  margin-top: 2px;
  font-size: 10px;
  letter-spacing: 2.4px;
  color: var(--cockpit-muted);
}

.login-button {
  width: 100%;
  height: 40px;
  font-size: 14px;
  letter-spacing: 2px;
}

.login-tip {
  margin-top: 16px;
  background: rgba(255, 255, 255, 0.03) !important;
  border: 1px solid var(--cockpit-line) !important;
}
</style>
