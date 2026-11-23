import request from '@/utils/request'

// 分页查询实验室列表（管理员）
export function getLabListApi(params) {
  return request.get('/lab/list', { params })
}

// 新增实验室（管理员）
export function createLabApi(data) {
  return request.post('/lab', data)
}

// 修改实验室（管理员）
export function updateLabApi(id, data) {
  return request.put(`/lab/${id}`, data)
}

// 删除实验室（管理员）
export function deleteLabApi(id) {
  return request.delete(`/lab/${id}`)
}

// 学生端实验室列表（登录即可）
export function getStudentLabListApi(params) {
  return request.get('/lab/student/list', { params })
}

// 学生端实验室详情 + 设备列表（登录即可）
export function getStudentLabDetailApi(id) {
  return request.get(`/lab/student/${id}`)
}
