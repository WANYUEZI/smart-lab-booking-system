<template>
  <div v-loading="loading" class="home-page">
    <!-- 欢迎横幅 -->
    <div class="hero">
      <div class="hero-left">
        <div class="avatar">{{ initial }}</div>
        <div class="hero-text">
          <div class="greeting">
            {{ greeting }}，{{ displayName }}
            <el-tag size="small" effect="light" class="role-tag">{{ roleText }}</el-tag>
          </div>
          <div class="sub">欢迎使用智能实验室预约系统 · 今天是 {{ todayText }}</div>
        </div>
      </div>
      <div class="hero-actions">
        <el-button @click="go('/manager/labs')">浏览实验室</el-button>
        <el-button type="primary" @click="go('/manager/ai')">打开 AI 助手</el-button>
      </div>
    </div>

    <!-- 数据概览 -->
    <div class="stats">
      <div
        v-for="item in stats"
        :key="item.label"
        class="stat-card"
        :class="{ clickable: item.path }"
        @click="item.path && go(item.path)"
      >
        <div class="stat-icon" :style="{ background: item.bg, color: item.color }">
          <el-icon :size="22"><component :is="item.icon" /></el-icon>
        </div>
        <div class="stat-body">
          <div class="stat-value">{{ item.value }}</div>
          <div class="stat-label">{{ item.label }}</div>
        </div>
      </div>
    </div>

    <!-- 主体两栏 -->
    <div class="main-grid">
      <!-- 学生：近期待办 -->
      <el-card v-if="!isAdmin" shadow="never" class="panel">
        <template #header>
          <div class="panel-head">
            <span>近期待办</span>
            <el-button link type="primary" @click="go('/manager/my-reservation')">全部预约</el-button>
          </div>
        </template>
        <el-empty v-if="upcoming.length === 0" description="暂无待进行的预约，去挑一间实验室吧" :image-size="80" />
        <div v-else class="up-list">
          <div v-for="item in upcoming" :key="item.id" class="up-item">
            <div class="date-block">
              <div class="date-day">{{ dayOf(item.date) }}</div>
              <div class="date-month">{{ monthOf(item.date) }}</div>
            </div>
            <div class="up-main">
              <div class="up-title">
                {{ item.lab_name || '实验室' }}
                <el-tag size="small" :type="statusType(item.status)">{{ statusText(item.status) }}</el-tag>
              </div>
              <div class="up-meta">
                {{ item.date }} {{ item.start_time }}-{{ item.end_time }}
                <span v-if="item.equipment_name"> · {{ item.equipment_name }}</span>
              </div>
            </div>
          </div>
        </div>
      </el-card>

      <!-- 管理员：待审核预约 -->
      <el-card v-if="isAdmin" shadow="never" class="panel">
        <template #header>
          <div class="panel-head">
            <span>待审核预约</span>
            <el-button link type="primary" @click="go('/manager/audit')">去审核</el-button>
          </div>
        </template>
        <el-empty v-if="pendingList.length === 0" description="没有待审核的预约" :image-size="80" />
        <div v-else class="up-list">
          <div v-for="item in pendingList" :key="item.id" class="up-item">
            <div class="date-block">
              <div class="date-day">{{ dayOf(item.date) }}</div>
              <div class="date-month">{{ monthOf(item.date) }}</div>
            </div>
            <div class="up-main">
              <div class="up-title">
                {{ item.lab_name || '实验室' }}
                <el-tag size="small" type="warning">待审核</el-tag>
              </div>
              <div class="up-meta">
                {{ item.user_name || '用户' }} · {{ item.date }} {{ item.start_time }}-{{ item.end_time }}
              </div>
            </div>
          </div>
        </div>
      </el-card>

      <!-- 开放实验室 -->
      <el-card shadow="never" class="panel">
        <template #header>
          <div class="panel-head">
            <span>正在开放的实验室</span>
            <el-button link type="primary" @click="go('/manager/labs')">查看全部</el-button>
          </div>
        </template>
        <el-empty v-if="openLabs.length === 0" description="暂时没有开放的实验室" :image-size="80" />
        <div v-else class="lab-list">
          <div v-for="lab in openLabs" :key="lab.id" class="lab-line" @click="go(`/manager/lab/${lab.id}`)">
            <div class="lab-line-icon">
              <el-icon :size="20"><OfficeBuilding /></el-icon>
            </div>
            <div class="lab-line-main">
              <div class="lab-line-name">{{ lab.name }}</div>
              <div class="lab-line-meta">
                {{ lab.location || '位置待定' }} · {{ lab.capacity }} 人 ·
                {{ lab.open_time && lab.close_time ? `${lab.open_time}-${lab.close_time}` : '时间待定' }}
              </div>
            </div>
            <el-icon class="arrow"><ArrowRight /></el-icon>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 快捷入口 -->
    <el-card shadow="never" class="panel quick-panel">
      <template #header>
        <div class="panel-head"><span>快捷入口</span></div>
      </template>
      <div class="quick-grid">
        <div v-for="entry in quickEntries" :key="entry.title" class="quick-item" @click="go(entry.path)">
          <div class="quick-icon" :style="{ background: entry.bg, color: entry.color }">
            <el-icon :size="22"><component :is="entry.icon" /></el-icon>
          </div>
          <div class="quick-text">
            <div class="quick-title">{{ entry.title }}</div>
            <div class="quick-desc">{{ entry.desc }}</div>
          </div>
        </div>
      </div>
    </el-card>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { useUser } from '@/utils/user'
import { getStudentLabListApi, getLabListApi } from '@/api/lab'
import { getReservationListApi } from '@/api/reservation'
import { getUserListApi } from '@/api/user'

const router = useRouter()
const { userInfo } = useUser()

const loading = ref(false)
const labs = ref([])
const myTotal = ref(0)
const myPending = ref(0)
const myApproved = ref(0)
const myList = ref([])
const labTotal = ref(0)
const pendingTotal = ref(0)
const allTotal = ref(0)
const userTotal = ref(0)
const pendingList = ref([])

const isAdmin = computed(() => userInfo.value?.role === 'admin')
const displayName = computed(() => userInfo.value?.name || userInfo.value?.username || '同学')
const initial = computed(() => (displayName.value || '用').slice(0, 1))
const roleText = computed(() => {
  const role = userInfo.value?.role
  if (role === 'admin') return '管理员'
  if (role === 'teacher') return '教师'
  return '学生'
})

const go = (path) => router.push(path)

const pad = (n) => String(n).padStart(2, '0')
const todayStr = () => {
  const d = new Date()
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`
}
const todayText = computed(() => {
  const d = new Date()
  const week = ['日', '一', '二', '三', '四', '五', '六'][d.getDay()]
  return `${d.getFullYear()} 年 ${d.getMonth() + 1} 月 ${d.getDate()} 日 星期${week}`
})
const greeting = computed(() => {
  const h = new Date().getHours()
  if (h < 6) return '夜深了'
  if (h < 9) return '早上好'
  if (h < 12) return '上午好'
  if (h < 14) return '中午好'
  if (h < 18) return '下午好'
  return '晚上好'
})

// 日期字符串 -> 月/日块
const dayOf = (date) => (date ? date.slice(8, 10) : '--')
const monthOf = (date) => (date ? `${Number(date.slice(5, 7))}月` : '')

const STATUS = {
  0: { text: '待审核', type: 'warning' },
  1: { text: '已通过', type: 'success' },
  2: { text: '已拒绝', type: 'danger' },
  3: { text: '已取消', type: 'info' },
  4: { text: '已完成', type: 'info' }
}
const statusText = (s) => STATUS[s]?.text || '未知'
const statusType = (s) => STATUS[s]?.type || 'info'

// 学生：待进行的预约（待审核/已通过，且日期不早于今天）
const upcoming = computed(() => {
  const today = todayStr()
  return myList.value
    .filter((r) => (r.status === 0 || r.status === 1) && r.date >= today)
    .sort((a, b) => (a.date + a.start_time).localeCompare(b.date + b.start_time))
    .slice(0, 3)
})

const openLabs = computed(() => labs.value.filter((l) => l.status === 1).slice(0, 5))
const openLabCount = computed(() => labs.value.filter((l) => l.status === 1).length)

const stats = computed(() => {
  if (isAdmin.value) {
    return [
      { label: '待审核预约', value: pendingTotal.value, icon: 'Clock', bg: '#fdf6ec', color: '#e6a23c', path: '/manager/audit' },
      { label: '实验室总数', value: labTotal.value, icon: 'OfficeBuilding', bg: '#ecf5ff', color: '#409eff', path: '/manager/lab' },
      { label: '预约总数', value: allTotal.value, icon: 'Calendar', bg: '#f0f9eb', color: '#67c23a', path: '/manager/audit' },
      { label: '注册用户', value: userTotal.value, icon: 'User', bg: '#f4f4f5', color: '#606266', path: '/manager/user' }
    ]
  }
  return [
    { label: '开放实验室', value: openLabCount.value, icon: 'OfficeBuilding', bg: '#ecf5ff', color: '#409eff', path: '/manager/labs' },
    { label: '我的预约', value: myTotal.value, icon: 'Calendar', bg: '#f0f9eb', color: '#67c23a', path: '/manager/my-reservation' },
    { label: '待审核', value: myPending.value, icon: 'Clock', bg: '#fdf6ec', color: '#e6a23c', path: '/manager/my-reservation' },
    { label: '已通过', value: myApproved.value, icon: 'CircleCheck', bg: '#e8f7f7', color: '#13c2c2', path: '/manager/my-reservation' }
  ]
})

const quickEntries = computed(() => {
  const base = [
    { title: 'AI 智能助手', desc: '用大白话查实验室、问规则、直接约', icon: 'ChatDotRound', bg: '#ecf5ff', color: '#409eff', path: '/manager/ai' },
    { title: '实验室列表', desc: '按名称搜实验室，查设备后预约', icon: 'OfficeBuilding', bg: '#f0f9eb', color: '#67c23a', path: '/manager/labs' },
    { title: '我的预约', desc: '查看审核进度、取消预约', icon: 'Calendar', bg: '#fdf6ec', color: '#e6a23c', path: '/manager/my-reservation' },
    { title: '预约月历', desc: '按月看课表与预约，点日期直接约', icon: 'Grid', bg: '#ecf5ff', color: '#409eff', path: '/manager/calendar' }
  ]
  if (isAdmin.value) {
    base.push(
      { title: '预约审核', desc: '处理待审核预约，通过或拒绝', icon: 'Stamp', bg: '#fef0f0', color: '#f56c6c', path: '/manager/audit' },
      { title: '实验室管理', desc: '新增、修改实验室与开放时间', icon: 'House', bg: '#f4f4f5', color: '#606266', path: '/manager/lab' },
      { title: '用户管理', desc: '管理账号、角色与状态', icon: 'User', bg: '#e8f7f7', color: '#13c2c2', path: '/manager/user' },
      { title: '操作日志', desc: '谁在什么时候做了什么，失败带原因', icon: 'Document', bg: '#f4f4f5', color: '#606266', path: '/manager/operation-log' },
      { title: '假期设置', desc: '设置放假区间，区间内全部不可预约', icon: 'Calendar', bg: '#fef0f0', color: '#f56c6c', path: '/manager/holiday' },
      { title: '课表导入', desc: '导入或录入课程表，有课时段自动拦截预约', icon: 'Notebook', bg: '#f0f9eb', color: '#67c23a', path: '/manager/course' }
    )
  }
  return base
})

const loadStudentData = async () => {
  const [labsRes, mineRes, pendingRes, approvedRes] = await Promise.all([
    getStudentLabListApi({ page: 1, page_size: 100 }),
    getReservationListApi({ page: 1, page_size: 10, mine: true }),
    getReservationListApi({ page: 1, page_size: 1, mine: true, status: 0 }),
    getReservationListApi({ page: 1, page_size: 1, mine: true, status: 1 })
  ])
  if (labsRes.code === 200) labs.value = labsRes.data.list || []
  if (mineRes.code === 200) {
    myList.value = mineRes.data.list || []
    myTotal.value = mineRes.data.total || 0
  }
  if (pendingRes.code === 200) myPending.value = pendingRes.data.total || 0
  if (approvedRes.code === 200) myApproved.value = approvedRes.data.total || 0
}

const loadAdminData = async () => {
  const [labRes, pendingRes, allRes, userRes, pendingPageRes] = await Promise.all([
    getLabListApi({ page: 1, page_size: 1 }),
    getReservationListApi({ page: 1, page_size: 1, status: 0 }),
    getReservationListApi({ page: 1, page_size: 1 }),
    getUserListApi({ page: 1, page_size: 1 }),
    getReservationListApi({ page: 1, page_size: 3, status: 0 })
  ])
  if (labRes.code === 200) labTotal.value = labRes.data.total || 0
  if (pendingRes.code === 200) pendingTotal.value = pendingRes.data.total || 0
  if (allRes.code === 200) allTotal.value = allRes.data.total || 0
  if (userRes.code === 200) userTotal.value = userRes.data.total || 0
  if (pendingPageRes.code === 200) pendingList.value = pendingPageRes.data.list || []

  // 管理员也展示开放实验室，随便览
  const labsRes = await getStudentLabListApi({ page: 1, page_size: 100 })
  if (labsRes.code === 200) labs.value = labsRes.data.list || []
}

const loadData = async () => {
  loading.value = true
  try {
    if (isAdmin.value) {
      await loadAdminData()
    } else {
      await loadStudentData()
    }
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<style scoped>
.home-page {
  padding: 4px;
}

/* 欢迎横幅 */
.hero {
  position: relative;
  overflow: hidden;
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 24px 26px;
  border-radius: 16px;
  background:
    radial-gradient(circle at 82% 18%, rgba(74, 108, 247, 0.16), transparent 38%),
    radial-gradient(circle at 96% 90%, rgba(34, 184, 207, 0.12), transparent 40%),
    linear-gradient(120deg, #f3f7ff 0%, #f8fbff 58%, #f2f8fb 100%);
  border: 1px solid #dfe8fb;
  box-shadow: 0 8px 26px rgba(50, 80, 160, 0.07);
  margin-bottom: 18px;
}

.hero::after {
  content: '';
  position: absolute;
  right: -46px;
  top: -58px;
  width: 190px;
  height: 190px;
  border-radius: 50%;
  background: linear-gradient(135deg, rgba(74, 108, 247, 0.16), rgba(34, 184, 207, 0.08));
  pointer-events: none;
}

.hero-left {
  position: relative;
  z-index: 1;
  display: flex;
  align-items: center;
  gap: 16px;
  min-width: 0;
}

.avatar {
  width: 54px;
  height: 54px;
  border-radius: 16px;
  background: linear-gradient(140deg, #4a6cf7 0%, #7b93ff 100%);
  color: #fff;
  font-size: 22px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  box-shadow: 0 6px 16px rgba(74, 108, 247, 0.28);
}

.hero-text {
  min-width: 0;
}

.greeting {
  font-size: 18px;
  font-weight: 600;
  color: #303133;
  display: flex;
  align-items: center;
  gap: 8px;
}

.role-tag {
  font-weight: normal;
}

.sub {
  margin-top: 6px;
  font-size: 13px;
  color: #909399;
}

.hero-actions {
  display: flex;
  gap: 10px;
  flex-shrink: 0;
}

.hero-actions .el-button + .el-button {
  margin-left: 0;
}

/* 数据概览 */
.stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}

.stat-card {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 18px 20px;
  background: #fff;
  border: 1px solid #e9eef8;
  border-radius: 14px;
  box-shadow: 0 6px 20px rgba(38, 60, 120, 0.05);
  transition: all 0.22s ease;
}

.stat-card.clickable {
  cursor: pointer;
}

.stat-card.clickable:hover {
  border-color: #c9d6ff;
  box-shadow: 0 10px 26px rgba(74, 108, 247, 0.13);
  transform: translateY(-2px);
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 13px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.stat-value {
  font-size: 24px;
  font-weight: 600;
  color: #1f2a44;
  line-height: 1.2;
}

.stat-label {
  font-size: 13px;
  color: #8a93a8;
  margin-top: 3px;
}

/* 两栏面板 */
.main-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 16px;
}

.panel {
  border-radius: 14px;
  border: 1px solid #e9eef8;
}

.panel :deep(.el-card__header) {
  padding: 15px 18px;
  border-bottom: 1px solid #f0f3fa;
}

.panel :deep(.el-card__body) {
  padding: 16px 18px;
}

.panel-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 15px;
  font-weight: 600;
  color: #1f2a44;
}

/* 待办条目 */
.up-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.up-item {
  display: flex;
  align-items: center;
  gap: 14px;
  padding: 12px 14px;
  border-radius: 11px;
  background: #f9fbff;
  border: 1px solid #eff3fa;
  transition: all 0.2s ease;
}

.up-item:hover {
  background: #f4f7ff;
  border-color: #dfe7fb;
}

.date-block {
  width: 50px;
  flex-shrink: 0;
  text-align: center;
  padding: 5px 0;
  border-radius: 10px;
  background: #fff;
  border: 1px solid #e4eaf6;
  box-shadow: 0 3px 8px rgba(40, 60, 120, 0.05);
}

.date-day {
  font-size: 18px;
  font-weight: 600;
  color: var(--brand-primary);
  line-height: 1.2;
}

.date-month {
  font-size: 12px;
  color: #8a93a8;
}

.up-main {
  min-width: 0;
}

.up-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 14px;
  font-weight: 600;
  color: #1f2a44;
}

.up-meta {
  margin-top: 4px;
  font-size: 12px;
  color: #8a93a8;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

/* 实验室列表 */
.lab-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.lab-line {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 11px 12px;
  border-radius: 11px;
  border: 1px solid #eff3fa;
  background: #fbfcff;
  cursor: pointer;
  transition: all 0.2s ease;
}

.lab-line:hover {
  background: #f5f8ff;
  border-color: #d4dffb;
  transform: translateX(2px);
}

.lab-line-icon {
  width: 38px;
  height: 38px;
  border-radius: 10px;
  background: #edf1ff;
  color: var(--brand-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.lab-line-main {
  flex: 1;
  min-width: 0;
}

.lab-line-name {
  font-size: 14px;
  font-weight: 600;
  color: #1f2a44;
}

.lab-line-meta {
  font-size: 12px;
  color: #8a93a8;
  margin-top: 4px;
}

.arrow {
  color: #c0c4cc;
}

/* 快捷入口 */
.quick-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}

.quick-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 15px 16px;
  border-radius: 11px;
  border: 1px solid #eff3fa;
  background: #fbfcff;
  cursor: pointer;
  transition: all 0.2s ease;
}

.quick-item:hover {
  border-color: #d4dffb;
  background: #f5f8ff;
  transform: translateY(-2px);
  box-shadow: 0 8px 20px rgba(74, 108, 247, 0.09);
}

.quick-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.quick-title {
  font-size: 14px;
  font-weight: 600;
  color: #1f2a44;
}

.quick-desc {
  font-size: 12px;
  color: #8a93a8;
  margin-top: 2px;
}

@media (max-width: 1200px) {
  .stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
  .main-grid {
    grid-template-columns: minmax(0, 1fr);
  }
  .quick-grid {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
