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
          <span class="login-title">电商运营助手</span>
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
  min-height: 70vh;
  display: flex;
  align-items: center;
  justify-content: center;
}

.login-card {
  width: 380px;
}

.login-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.login-title {
  font-size: 16px;
  font-weight: 600;
}

.login-button {
  width: 100%;
}

.login-tip {
  margin-top: 16px;
}
</style>
