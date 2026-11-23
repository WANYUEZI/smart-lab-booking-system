<template>
  <el-container class="layout-wrapper">
    <!-- 顶部栏 -->
    <el-header class="layout-header" height="64px">
      <div class="header-left">
        <span class="brand-badge">
          <svg
            class="flask-icon"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            stroke-width="2"
            stroke-linecap="round"
            stroke-linejoin="round"
          >
            <path d="M9 3h6" />
            <path d="M10 3v5.5L4.8 17.5A2 2 0 0 0 6.6 20.5h10.8a2 2 0 0 0 1.8-3L14 8.5V3" />
            <path d="M7 14h10" />
          </svg>
        </span>
        <div class="brand-text">
          <span class="system-title">智能实验室预约系统</span>
          <span class="system-sub">LAB RESERVATION</span>
        </div>
      </div>
      <el-dropdown class="header-right" trigger="click" @command="handleCommand">
        <div class="user-info">
          <span class="user-avatar">{{ initial }}</span>
          <div class="user-meta">
            <span class="user-name">{{ displayName }}</span>
            <span class="user-role">{{ roleText }}</span>
          </div>
          <el-icon class="user-arrow"><ArrowDown /></el-icon>
        </div>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item command="profile">
              <el-icon><User /></el-icon>
              个人信息
            </el-dropdown-item>
            <el-dropdown-item command="password">
              <el-icon><Key /></el-icon>
              修改密码
            </el-dropdown-item>
            <el-dropdown-item command="logout" divided>
              <el-icon><SwitchButton /></el-icon>
              退出登录
            </el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </el-header>

    <el-container>
      <!-- 左侧菜单 -->
      <el-aside width="200px" class="layout-aside">
        <el-menu :default-active="activeMenu" router class="side-menu">
          <el-menu-item index="/manager/home">
            <el-icon><Grid /></el-icon>
            <span>系统首页</span>
          </el-menu-item>
          <el-menu-item index="/manager/ai">
            <el-icon><ChatDotRound /></el-icon>
            <span>AI智能助手</span>
          </el-menu-item>
          <el-menu-item index="/manager/labs">
            <el-icon><OfficeBuilding /></el-icon>
            <span>实验室列表</span>
          </el-menu-item>
          <el-menu-item index="/manager/my-reservation">
            <el-icon><Calendar /></el-icon>
            <span>我的预约</span>
          </el-menu-item>
          <el-menu-item index="/manager/calendar">
            <el-icon><Grid /></el-icon>
            <span>预约月历</span>
          </el-menu-item>
          <el-menu-item v-if="isAdmin" index="/manager/lab">
            <el-icon><House /></el-icon>
            <span>实验室管理</span>
          </el-menu-item>
          <el-menu-item v-if="isAdmin" index="/manager/device">
            <el-icon><Setting /></el-icon>
            <span>设备列表管理</span>
          </el-menu-item>
          <el-menu-item v-if="isAdmin" index="/manager/audit">
            <el-icon><Stamp /></el-icon>
            <span>预约审核</span>
          </el-menu-item>
          <el-menu-item v-if="isAdmin" index="/manager/operation-log">
            <el-icon><Document /></el-icon>
            <span>操作日志</span>
          </el-menu-item>
          <el-menu-item v-if="isAdmin" index="/manager/holiday">
            <el-icon><Calendar /></el-icon>
            <span>假期设置</span>
          </el-menu-item>
          <el-menu-item v-if="isAdmin" index="/manager/course">
            <el-icon><Notebook /></el-icon>
            <span>课表导入</span>
          </el-menu-item>
          <el-menu-item v-if="isAdmin" index="/manager/user">
            <el-icon><User /></el-icon>
            <span>用户管理</span>
          </el-menu-item>
        </el-menu>
      </el-aside>

      <!-- 右侧内容 -->
      <el-main class="layout-main">
        <router-view />
      </el-main>
    </el-container>

    <!-- 全局悬浮入口，任意页面都能快速找 AI -->
    <button
      v-if="route.path !== '/manager/ai'"
      class="ai-fab"
      title="打开 AI 智能助手"
      @click="router.push('/manager/ai')"
    >
      <span class="ai-fab-mark">AI</span>
      <span class="ai-fab-text">问助手</span>
    </button>
  </el-container>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { useUser } from '@/utils/user'
import { logout } from '@/utils/auth'

const route = useRoute()
const router = useRouter()
const activeMenu = computed(() => route.path)

const { userInfo } = useUser()
// 右上角显示：优先显示姓名，没有就用用户名
const displayName = computed(() => userInfo.value?.name || userInfo.value?.username || '用户')
const initial = computed(() => (displayName.value || '用').trim().slice(0, 1))
const roleText = computed(() => {
  const role = userInfo.value?.role
  if (role === 'admin') return '管理员'
  if (role === 'teacher') return '教师'
  return '学生'
})
// 是否管理员，控制"用户管理"菜单显示
const isAdmin = computed(() => userInfo.value?.role === 'admin')

const handleCommand = (command) => {
  if (command === 'profile') {
    router.push('/manager/profile')
  } else if (command === 'password') {
    router.push('/manager/password')
  } else if (command === 'logout') {
    logout()
    ElMessage.success('已退出登录')
    router.push('/login')
  }
}
</script>

<style scoped>
.layout-wrapper {
  min-height: 100vh;
  background: #f3f6fc;
}

/* 顶部栏 */
.layout-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 22px;
  background: linear-gradient(100deg, #3853d6 0%, #4a6cf7 55%, #6a8bff 100%);
  box-shadow: 0 6px 22px rgba(43, 71, 190, 0.22);
  position: relative;
  z-index: 10;
}

.header-left {
  display: flex;
  align-items: center;
  gap: 12px;
}

.brand-badge {
  width: 38px;
  height: 38px;
  border-radius: 11px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.16);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.22);
}

.flask-icon {
  width: 22px;
  height: 22px;
  color: #fff;
}

.brand-text {
  display: flex;
  flex-direction: column;
  line-height: 1.15;
}

.system-title {
  font-size: 18px;
  font-weight: 600;
  color: #fff;
  letter-spacing: 0.5px;
}

.system-sub {
  margin-top: 3px;
  font-size: 10px;
  letter-spacing: 2px;
  color: rgba(255, 255, 255, 0.65);
}

.header-right {
  display: flex;
  align-items: center;
  cursor: pointer;
  outline: none;
}

.user-info {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 6px 12px 6px 7px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.13);
  border: 1px solid rgba(255, 255, 255, 0.18);
  transition: background 0.2s ease;
}

.user-info:hover {
  background: rgba(255, 255, 255, 0.22);
}

.user-avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  background: #fff;
  color: var(--brand-primary);
  font-size: 15px;
  font-weight: 600;
}

.user-meta {
  display: flex;
  flex-direction: column;
  line-height: 1.25;
}

.user-name {
  font-size: 13px;
  font-weight: 500;
  color: #fff;
}

.user-role {
  font-size: 11px;
  color: rgba(255, 255, 255, 0.7);
}

.user-arrow {
  color: rgba(255, 255, 255, 0.85);
  font-size: 12px;
}

/* 侧边栏 */
.layout-aside {
  background: #fff;
  border-right: 1px solid #e9eeFa;
  box-shadow: 4px 0 18px rgba(35, 55, 110, 0.04);
}

.side-menu {
  border-right: none;
  background: transparent;
  padding: 10px 8px 18px;
}

.side-menu :deep(.el-menu-item) {
  height: 46px;
  margin: 4px 6px;
  border-radius: 10px;
  color: #59637d;
  font-size: 14px;
  transition: all 0.2s ease;
}

.side-menu :deep(.el-menu-item:hover) {
  background: #f3f6ff;
  color: var(--brand-primary);
}

.side-menu :deep(.el-menu-item.is-active) {
  background: linear-gradient(100deg, #4a6cf7 0%, #6a8bff 100%);
  color: #fff;
  box-shadow: 0 6px 14px rgba(74, 108, 247, 0.26);
}

.side-menu :deep(.el-menu-item.is-active .el-icon) {
  color: #fff;
}

.side-menu :deep(.el-menu-item .el-icon) {
  font-size: 17px;
}

/* 内容区 */
.layout-main {
  padding: 22px 24px 28px;
  background:
    radial-gradient(circle at 92% 4%, rgba(106, 139, 255, 0.08), transparent 34%),
    #f3f6fc;
  overflow-x: hidden;
}

.ai-fab {
  position: fixed;
  right: 26px;
  bottom: 28px;
  z-index: 20;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 16px 10px 10px;
  border: 0;
  border-radius: 999px;
  background: linear-gradient(135deg, #4a6cf7, #22b8cf);
  color: #fff;
  cursor: pointer;
  box-shadow: 0 12px 28px rgba(74, 108, 247, 0.34);
  transition: transform 0.2s ease, box-shadow 0.2s ease;
}

.ai-fab:hover {
  transform: translateY(-2px);
  box-shadow: 0 16px 32px rgba(74, 108, 247, 0.42);
}

.ai-fab-mark {
  width: 30px;
  height: 30px;
  border-radius: 50%;
  display: grid;
  place-items: center;
  background: rgba(255, 255, 255, 0.2);
  font-size: 12px;
  font-weight: 700;
}

.ai-fab-text {
  font-size: 13px;
  font-weight: 500;
  letter-spacing: 0.5px;
}
</style>
