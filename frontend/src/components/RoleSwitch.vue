<script setup lang="ts">
import { ROLE_TEXT, currentRole, setRole } from '../composables/useRole'

function onChange(value: string) {
  setRole(value === 'admin' ? 'admin' : 'operator')
}
</script>

<template>
  <el-space>
    <el-text type="info" size="small">当前角色</el-text>
    <el-select
      :model-value="currentRole"
      size="small"
      style="width: 120px"
      @change="onChange"
    >
      <el-option label="运营人员" value="operator" />
      <el-option label="运营主管" value="admin" />
    </el-select>
    <el-tag size="small" effect="plain" :type="currentRole === 'admin' ? 'warning' : 'info'">
      {{ ROLE_TEXT[currentRole] }}
    </el-tag>
  </el-space>
</template>
