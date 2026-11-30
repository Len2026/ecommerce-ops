<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'

import { api, type Shop } from '../api/client'

const props = defineProps<{ modelValue: boolean; shop?: Shop | null }>()
const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void
  (e: 'saved', shop: Shop): void
}>()

const platforms = ['淘宝', '天猫', '抖音', '京东', '拼多多', '其他']
const formRef = ref<FormInstance>()
const saving = ref(false)
const form = reactive({ name: '', platform: '淘宝' })

const visible = computed({
  get: () => props.modelValue,
  set: (value: boolean) => emit('update:modelValue', value),
})
const title = computed(() => (props.shop ? '编辑店铺' : '新建店铺'))

const rules: FormRules = {
  name: [{ required: true, message: '请输入店铺名称', trigger: 'blur' }],
  platform: [{ required: true, message: '请选择平台', trigger: 'change' }],
}

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return
    form.name = props.shop?.name ?? ''
    form.platform = props.shop?.platform ?? '淘宝'
    formRef.value?.clearValidate()
  },
)

async function submit() {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  saving.value = true
  try {
    const payload = { name: form.name.trim(), platform: form.platform }
    const saved = props.shop
      ? await api.shops.update(props.shop.id, payload)
      : await api.shops.create(payload)
    ElMessage.success(props.shop ? '店铺已更新' : '店铺已创建')
    emit('saved', saved)
    visible.value = false
  } catch (error) {
    ElMessage.error(error instanceof Error ? error.message : '保存失败')
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <el-dialog v-model="visible" :title="title" width="440px" destroy-on-close>
    <el-form ref="formRef" :model="form" :rules="rules" label-width="88px">
      <el-form-item label="店铺名称" prop="name">
        <el-input v-model="form.name" maxlength="128" placeholder="如：示例服饰店" />
      </el-form-item>
      <el-form-item label="所属平台" prop="platform">
        <el-select v-model="form.platform" placeholder="请选择平台">
          <el-option v-for="item in platforms" :key="item" :label="item" :value="item" />
        </el-select>
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="saving" @click="submit">保存</el-button>
    </template>
  </el-dialog>
</template>
