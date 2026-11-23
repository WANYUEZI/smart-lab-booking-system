import { createRouter, createWebHistory } from 'vue-router'
import { getToken } from '@/utils/auth'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    { path: '/', redirect: '/login' },
    { path: '/login', name: 'Login', component: () => import('@/views/Login.vue') },
    { path: '/register', name: 'Register', component: () => import('@/views/Register.vue') },
    {
      path: '/manager',
      component: () => import('@/layout/Layout.vue'),
      children: [
        { path: 'home', name: 'Home', component: () => import('@/views/Home.vue') },
        { path: 'profile', name: 'Profile', component: () => import('@/views/Profile.vue') },
        { path: 'password', name: 'ChangePassword', component: () => import('@/views/ChangePassword.vue') },
        { path: 'lab', name: 'Lab', component: () => import('@/views/Lab.vue') },
        { path: 'device', name: 'Device', component: () => import('@/views/Device.vue') },
        { path: 'user', name: 'User', component: () => import('@/views/User.vue') },
        { path: 'labs', name: 'StudentLabs', component: () => import('@/views/StudentLabs.vue') },
        { path: 'calendar', name: 'Calendar', component: () => import('@/views/Calendar.vue') },
        { path: 'lab/:id', name: 'StudentLabDetail', component: () => import('@/views/StudentLabDetail.vue') },
        { path: 'my-reservation', name: 'MyReservation', component: () => import('@/views/MyReservation.vue') },
        { path: 'audit', name: 'ReservationAdmin', component: () => import('@/views/ReservationAdmin.vue') },
        { path: 'operation-log', name: 'OperationLog', component: () => import('@/views/OperationLog.vue') },
        { path: 'holiday', name: 'Holiday', component: () => import('@/views/Holiday.vue') },
        { path: 'course', name: 'Course', component: () => import('@/views/Course.vue') },
        { path: 'ai', name: 'AiChat', component: () => import('@/views/AiChat.vue') }
      ]
    }
  ]
})

// 路由守卫
router.beforeEach((to, from, next) => {
  const token = getToken()
  if (to.path === '/login' || to.path === '/register') {
    next()
  } else {
    token ? next() : next('/login')
  }
})

export default router
