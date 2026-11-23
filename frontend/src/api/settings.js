import request from '@/utils/request'

// 公开开关（登录/注册页用，无需登录）
export function getPublicSettingsApi() {
  return request.get('/settings/public')
}

// 开关自助注册（管理员）
export function updateRegistrationSettingApi(enabled) {
  return request.put('/settings/registration', { enabled })
}
