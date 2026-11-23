import request from '@/utils/request'

// 某实验室某月的课表占用 + 预约情况（登录即可）
export function getCalendarMonthApi(params) {
  return request.get('/calendar/month', { params })
}
