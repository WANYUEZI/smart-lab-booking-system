import request from '@/utils/request'
import { getToken } from '@/utils/auth'

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api'

// 获取当前登录用户信息
export function getUserInfoApi() {
  return request.get('/user/info')
}

// 修改当前登录用户信息
export function updateUserInfoApi(data) {
  return request.put('/user/update', data)
}

// 修改当前登录用户密码
export function changePasswordApi(data) {
  return request.put('/user/password', data)
}

// 分页查询用户列表（管理员）
export function getUserListApi(params) {
  return request.get('/user/list', { params })
}

// 新增用户（管理员）
export function createUserApi(data) {
  return request.post('/user', data)
}

// 修改用户（管理员）
export function updateUserApi(id, data) {
  return request.put(`/user/${id}`, data)
}

// 删除用户（管理员）
export function deleteUserApi(id) {
  return request.delete(`/user/${id}`)
}

// 批量导入账号（管理员）
export function importUsersApi(formData) {
  return request.post('/user/import', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

// 导出账号 CSV（管理员，fetch 取 blob）
export async function exportUsersCsv() {
  const res = await fetch(`${API_BASE}/user/export`, {
    headers: { Authorization: `Bearer ${getToken()}` }
  })
  if (!res.ok) throw new Error(`导出失败（${res.status}）`)
  const blob = await res.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `账号_${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}
