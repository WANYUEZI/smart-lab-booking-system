import request from '@/utils/request'

// 分页查询设备列表（管理员）
export function getEquipmentListApi(params) {
  return request.get('/equipment/list', { params })
}

// 新增设备（管理员）
export function createEquipmentApi(data) {
  return request.post('/equipment', data)
}

// 修改设备（管理员）
export function updateEquipmentApi(id, data) {
  return request.put(`/equipment/${id}`, data)
}

// 删除设备（管理员）
export function deleteEquipmentApi(id) {
  return request.delete(`/equipment/${id}`)
}
