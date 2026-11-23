import request from '@/utils/request'
import { getToken } from '@/utils/auth'

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api'

// 课表分页（管理员）
export function getCourseListApi(params) {
  return request.get('/course/list', { params })
}

// 节次时间配置
export function getCoursePeriodsApi() {
  return request.get('/course/periods')
}

export function updateCoursePeriodsApi(items) {
  return request.put('/course/periods', { items })
}

// 手动录入（管理员）
export function createCourseApi(data) {
  return request.post('/course', data)
}

// 导入 Excel / CSV（管理员）
export function importCourseApi(formData) {
  return request.post('/course/import', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })
}

// 删除单条课表
export function deleteCourseApi(id) {
  return request.delete(`/course/${id}`)
}

// 清空全部课表占用
export function clearAllCourseApi() {
  return request.delete('/course/all')
}

// 清空某个实验室的课表占用
export function clearLabCourseApi(labId) {
  return request.delete(`/course/lab/${labId}`)
}

// 导出 CSV（带 token 用 fetch 拿 blob，再触发下载）
export async function exportCourseCsv() {
  const res = await fetch(`${API_BASE}/course/export`, {
    headers: { Authorization: `Bearer ${getToken()}` }
  })
  if (!res.ok) throw new Error(`导出失败（${res.status}）`)
  const blob = await res.blob()
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = `课表_${new Date().toISOString().slice(0, 10)}.csv`
  a.click()
  URL.revokeObjectURL(url)
}
