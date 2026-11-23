import request from '@/utils/request'

// 假期列表（登录即可读）
export function getHolidayListApi(params) {
  return request.get('/holiday/list', { params })
}

// 新增假期（管理员）
export function createHolidayApi(data) {
  return request.post('/holiday', data)
}

// 修改假期（管理员）
export function updateHolidayApi(id, data) {
  return request.put(`/holiday/${id}`, data)
}

// 删除假期（管理员）
export function deleteHolidayApi(id) {
  return request.delete(`/holiday/${id}`)
}
