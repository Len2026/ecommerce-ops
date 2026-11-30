<script setup lang="ts">
import { computed, reactive, ref, watch } from 'vue'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'

import { api, type Product, type ProductPayload, type Shop } from '../api/client'

const props = defineProps<{
  modelValue: boolean
  shops: Shop[]
  product?: Product | null
  defaultShopId?: number
}>()
const emit = defineEmits<{
  (e: 'update:modelValue', value: boolean): void
  (e: 'saved', product: Product): void
}>()

const formRef = ref<FormInstance>()
const saving = ref(false)

const form = reactive({
  shop_id: 0,
  name: '',
  category: '服饰',
  price: 0,
  main_sku_note: '',
  status: 'on_sale' as 'on_sale' | 'paused',
})

const visible = computed({
  get: () => props.modelValue,
  set: (value: boolean) => emit('update:modelValue', value),
})
const title = computed(() => (props.product ? '编辑商品' : '新建商品'))

const rules: FormRules = {
  shop_id: [{ required: true, message: '请选择所属店铺', trigger: 'change' }],
  name: [{ required: true, message: '请输入商品名称', trigger: 'blur' }],
  price: [{ required: true, message: '请输入售价', trigger: 'blur' }],
}

watch(
  () => props.modelValue,
  (open) => {
    if (!open) return
    const product = props.product
    form.shop_id = product?.shop_id ?? props.defaultShopId ?? props.shops[0]?.id ?? 0
    form.name = product?.name ?? ''
    form.category = product?.category ?? '服饰'
    form.price = product?.price ?? 0
    form.main_sku_note = product?.main_sku_note ?? ''
    form.status = product?.status ?? 'on_sale'
    formRef.value?.clearValidate()
  },
)

async function submit() {
  if (!formRef.value) return
  const valid = await formRef.value.validate().catch(() => false)
  if (!valid) return

  const payload: ProductPayload = {
    shop_id: form.shop_id,
    name: form.name.trim(),
    category: form.category.trim() || '未分类',
    price: Number(form.price),
    main_sku_note: form.main_sku_note.trim() || null,
    status: form.status,
  }

  saving.value = true
  try {
    const saved = props.product
      ? await api.products.update(props.product.id, payload)
      : await api.products.create(payload)
    ElMessage.success(props.product ? '商品已更新' : '商品已创建，可进入工作台补充 SKU')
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
  <el-dialog v-model="visible" :title="title" width="520px" destroy-on-close>
    <el-form ref="formRef" :model="form" :rules="rules" label-width="100px">
      <el-form-item label="所属店铺" prop="shop_id">
        <el-select v-model="form.shop_id" placeholder="请选择店铺">
          <el-option
            v-for="shop in shops"
            :key="shop.id"
            :label="`${shop.name}（${shop.platform}）`"
            :value="shop.id"
          />
        </el-select>
      </el-form-item>
      <el-form-item label="商品名称" prop="name">
        <el-input v-model="form.name" maxlength="128" placeholder="如：夏季防晒衣" />
      </el-form-item>
      <el-form-item label="所属品类" prop="category">
        <el-input v-model="form.category" maxlength="64" />
      </el-form-item>
      <el-form-item label="售价" prop="price">
        <el-input-number v-model="form.price" :min="0" :precision="2" :step="10" />
      </el-form-item>
      <el-form-item label="主推 SKU 说明">
        <el-input
          v-model="form.main_sku_note"
          maxlength="255"
          placeholder="如：凉感防晒面料 / UPF50+"
        />
      </el-form-item>
      <el-form-item label="上架状态">
        <el-radio-group v-model="form.status">
          <el-radio value="on_sale">在售</el-radio>
          <el-radio value="paused">暂停</el-radio>
        </el-radio-group>
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="visible = false">取消</el-button>
      <el-button type="primary" :loading="saving" @click="submit">保存</el-button>
    </template>
  </el-dialog>
</template>
