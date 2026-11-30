import { ref } from 'vue'

export type Role = 'operator' | 'admin'

const STORAGE_KEY = 'ecommerce-ops-role'

export const ROLE_TEXT: Record<Role, string> = {
  operator: '运营人员',
  admin: '运营主管',
}

function readRole(): Role {
  try {
    return localStorage.getItem(STORAGE_KEY) === 'admin' ? 'admin' : 'operator'
  } catch {
    return 'operator'
  }
}

/** 一期仅前端角色切换（存 localStorage），后端不做真实鉴权（SPEC 第 3 节）。 */
export const currentRole = ref<Role>(readRole())

export function setRole(role: Role) {
  currentRole.value = role
  try {
    localStorage.setItem(STORAGE_KEY, role)
  } catch {
    /* 隐私模式下忽略 */
  }
}

export function reviewerText(reviewer: string | null): string {
  if (!reviewer) return '-'
  return reviewer === 'admin' || reviewer === 'operator'
    ? `${ROLE_TEXT[reviewer]}（${reviewer}）`
    : reviewer
}
