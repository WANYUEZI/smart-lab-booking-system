import request from '@/utils/request'

// 操作日志分页查询（管理员）
export function getOperationLogListApi(params) {
  return request.get('/operation-log/list', { params })
}

// 操作日志概览统计（管理员）
export function getOperationLogStatsApi() {
  return request.get('/operation-log/stats')
}
