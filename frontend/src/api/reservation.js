import request from '@/utils/request'

// 提交预约（登录用户）
export function createReservationApi(data) {
  return request.post('/reservation', data)
}

// 预约分页列表：学生只看自己，管理员看全部
export function getReservationListApi(params) {
  return request.get('/reservation/list', { params })
}

// 取消预约（本人，待审核/已通过）
export function cancelReservationApi(id) {
  return request.put(`/reservation/${id}/cancel`)
}

// 审核预约（管理员，status: 1通过 2拒绝，access_password 可选）
export function auditReservationApi(id, data) {
  return request.put(`/reservation/${id}/audit`, data)
}
