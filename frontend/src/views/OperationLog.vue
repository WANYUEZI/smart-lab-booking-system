<template>
  <el-card class="log-page">
    <template #header>
      <div class="card-header">
        <span>操作日志</span>
        <span class="card-tip">记录登录、预约、审核、增删改、上传和 AI 对话，便于排查问题</span>
      </div>
    </template>

    <!-- 概览 -->
    <div class="stat-row">
      <div class="stat-box">
        <div class="stat-icon blue"><el-icon :size="20"><DataLine /></el-icon></div>
        <div>
          <div class="stat-value">{{ stats.today_total }}</div>
          <div class="stat-label">今日操作</div>
        </div>
      </div>
      <div class="stat-box">
        <div class="stat-icon red"><el-icon :size="20"><Warning /></el-icon></div>
        <div>
          <div class="stat-value" :class="{ danger: stats.today_failed > 0 }">{{ stats.today_failed }}</div>
          <div class="stat-label">今日失败</div>
        </div>
      </div>
      <div class="stat-box">
        <div class="stat-icon green"><el-icon :size="20"><TrendCharts /></el-icon></div>
        <div>
          <div class="stat-value">{{ stats.week_total }}</div>
          <div class="stat-label">近 7 天操作</div>
        </div>
      </div>
      <div class="stat-box">
        <div class="stat-icon orange"><el-icon :size="20"><User /></el-icon></div>
        <div>
          <div class="stat-value">{{ stats.week_users }}</div>
          <div class="stat-label">近 7 天活跃账号</div>
        </div>
      </div>
    </div>

    <!-- 筛选 -->
    <div class="filter-bar">
      <el-select
        v-model="query.action"
        placeholder="全部动作"
        clearable
        filterable
        style="width: 200px"
      >
        <el-option-group v-for="group in actionGroups" :key="group.label" :label="group.label">
          <el-option
            v-for="item in group.items"
            :key="item.value"
            :label="item.label"
            :value="item.value"
          />
        </el-option-group>
      </el-select>
      <el-input
        v-model="query.user_keyword"
        placeholder="执行者工号 / 姓名"
        clearable
        style="width: 180px"
        @keyup.enter="handleSearch"
        @clear="handleSearch"
      />
      <el-select v-model="query.success" placeholder="结果" clearable style="width: 120px">
        <el-option label="全部" :value="null" />
        <el-option label="成功" :value="true" />
        <el-option label="失败" :value="false" />
      </el-select>
      <el-date-picker
        v-model="dateRange"
        type="daterange"
        range-separator="至"
        start-placeholder="开始日期"
        end-placeholder="结束日期"
        value-format="YYYY-MM-DD"
        style="width: 250px"
      />
      <el-button type="primary" @click="handleSearch">筛选</el-button>
      <el-button @click="handleReset">清空</el-button>
    </div>

    <!-- 表格 -->
    <el-table v-loading="loading" :data="tableData" stripe border empty-text="暂无操作记录">
      <el-table-column label="时间" width="120">
        <template #default="{ row }">
          <div class="time-cell">
            <div class="time-date">{{ timePart(row.create_time, 0) }}</div>
            <div class="time-clock">{{ timePart(row.create_time, 1) }}</div>
          </div>
        </template>
      </el-table-column>

      <el-table-column label="执行者" width="170">
        <template #default="{ row }">
          <div class="user-cell">
            <div class="user-avatar">{{ initialOf(row) }}</div>
            <div class="user-text">
              <div class="user-line">
                <span class="user-name">{{ row.user_name || '未登录用户' }}</span>
                <span class="user-account">{{ row.username || '-' }}</span>
              </div>
              <div class="user-role">{{ roleOf(row) }}</div>
            </div>
          </div>
        </template>
      </el-table-column>

      <el-table-column label="动作" width="190">
        <template #default="{ row }">
          <div class="action-cell">
            <span class="action-badge" :style="actionStyle(row.action)">
              {{ actionLabel(row.action) }}
            </span>
            <span class="action-code">{{ row.action }}</span>
          </div>
        </template>
      </el-table-column>

      <el-table-column label="结果" width="80" align="center">
        <template #default="{ row }">
          <el-tag :type="row.success ? 'success' : 'danger'" size="small">
            {{ row.success ? '成功' : '失败' }}
          </el-tag>
        </template>
      </el-table-column>

      <el-table-column label="详情" min-width="320">
        <template #default="{ row }">
          <div class="detail-cell">
            <span class="detail-text" :class="{ 'detail-fail': !row.success }">
              {{ describe(row) || '-' }}
            </span>
            <el-button v-if="row.detail" link type="primary" @click="showDetail(row)">查看</el-button>
          </div>
        </template>
      </el-table-column>

      <el-table-column prop="ip" label="IP" width="125">
        <template #default="{ row }">
          <span class="ip-text">{{ row.ip || '-' }}</span>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div class="pagination">
      <el-pagination
        v-model:current-page="query.page"
        v-model:page-size="query.page_size"
        :total="total"
        :page-sizes="[10, 20, 50, 100]"
        layout="total, sizes, prev, pager, next"
        background
        @size-change="loadData"
        @current-change="loadData"
      />
    </div>

    <!-- 详情弹窗 -->
    <el-dialog v-model="detailVisible" title="这条操作到底做了什么" width="640px">
      <template v-if="currentRow">
        <div class="dialog-summary" :class="{ fail: !currentRow.success }">
          {{ describe(currentRow) }}
        </div>
        <el-descriptions :column="2" border size="small" class="dialog-meta">
          <el-descriptions-item label="时间">{{ currentRow.create_time }}</el-descriptions-item>
          <el-descriptions-item label="结果">
            <el-tag :type="currentRow.success ? 'success' : 'danger'" size="small">
              {{ currentRow.success ? '成功' : '失败' }}
            </el-tag>
          </el-descriptions-item>
          <el-descriptions-item label="执行者">
            {{ currentRow.user_name || '-' }}（{{ currentRow.username || '-' }}）
          </el-descriptions-item>
          <el-descriptions-item label="IP">{{ currentRow.ip || '-' }}</el-descriptions-item>
          <el-descriptions-item label="动作" :span="2">
            {{ actionLabel(currentRow.action) }}
            <span class="action-code">{{ currentRow.action }}</span>
          </el-descriptions-item>
        </el-descriptions>

        <div class="raw-title">原始数据（detail）</div>
        <pre class="detail-json">{{ prettyDetail }}</pre>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { getOperationLogListApi, getOperationLogStatsApi } from '@/api/operationLog'

// 动作 -> 中文名 + 分类，界面不再直接怼英文 code
const ACTIONS = {
  auth_login: { label: '登录', group: '账号与权限', color: '#909399' },
  auth_register: { label: '注册账号', group: '账号与权限', color: '#909399' },
  user_profile_update: { label: '修改个人资料', group: '账号与权限', color: '#909399' },
  user_password_change: { label: '修改密码', group: '账号与权限', color: '#909399' },
  user_create: { label: '新增用户', group: '账号与权限', color: '#909399' },
  user_update: { label: '修改用户', group: '账号与权限', color: '#909399' },
  user_delete: { label: '删除用户', group: '账号与权限', color: '#909399' },
  user_import: { label: '批量导入账号', group: '账号与权限', color: '#909399' },
  booking_create: { label: '提交预约', group: '预约', color: '#409eff' },
  booking_cancel: { label: '取消预约', group: '预约', color: '#409eff' },
  booking_audit: { label: '审核预约', group: '预约', color: '#409eff' },
  lab_create: { label: '新增实验室', group: '实验室与设备', color: '#67c23a' },
  lab_update: { label: '修改实验室', group: '实验室与设备', color: '#67c23a' },
  lab_delete: { label: '删除实验室', group: '实验室与设备', color: '#67c23a' },
  equipment_create: { label: '新增设备', group: '实验室与设备', color: '#e6a23c' },
  equipment_update: { label: '修改设备', group: '实验室与设备', color: '#e6a23c' },
  equipment_delete: { label: '删除设备', group: '实验室与设备', color: '#e6a23c' },
  file_upload: { label: '上传文件', group: '文件与 AI', color: '#13c2c2' },
  ai_chat: { label: 'AI 对话', group: '文件与 AI', color: '#597ef7' },
  holiday_create: { label: '新增假期', group: '系统设置', color: '#8c8c8c' },
  holiday_update: { label: '修改假期', group: '系统设置', color: '#8c8c8c' },
  holiday_delete: { label: '删除假期', group: '系统设置', color: '#8c8c8c' },
  course_import: { label: '导入课表', group: '系统设置', color: '#67c23a' },
  course_create: { label: '录入课表', group: '系统设置', color: '#67c23a' },
  course_delete: { label: '删除课表', group: '系统设置', color: '#67c23a' },
  course_clear_lab: { label: '清空课室课表', group: '系统设置', color: '#67c23a' },
  course_clear_all: { label: '清空全部课表', group: '系统设置', color: '#67c23a' },
  course_period_update: { label: '修改节次时间', group: '系统设置', color: '#67c23a' },
  setting_registration_update: { label: '开关自助注册', group: '系统设置', color: '#8c8c8c' }
}

const FIELD_LABELS = {
  name: '姓名/名称',
  location: '位置',
  capacity: '容量',
  open_time: '开放时间',
  close_time: '关闭时间',
  status: '状态',
  description: '描述',
  role: '角色',
  email: '邮箱',
  phone: '手机号',
  avatar: '头像',
  spec: '规格',
  quantity: '数量',
  img: '图片',
  remark: '备注',
  start_date: '开始日期',
  end_date: '结束日期'
}

const actionGroups = computed(() => {
  const groups = new Map()
  Object.entries(ACTIONS).forEach(([value, meta]) => {
    if (!groups.has(meta.group)) groups.set(meta.group, [])
    groups.get(meta.group).push({ value, label: meta.label })
  })
  return Array.from(groups, ([label, items]) => ({ label, items }))
})

const actionLabel = (action) => ACTIONS[action]?.label || action || '-'
const actionStyle = (action) => {
  const color = ACTIONS[action]?.color || '#909399'
  return { color, borderColor: color + '55', background: color + '14' }
}

const loading = ref(false)
const tableData = ref([])
const total = ref(0)
const dateRange = ref([])
const stats = ref({ today_total: 0, today_failed: 0, week_total: 0, week_failed: 0, week_users: 0 })

const query = reactive({
  page: 1,
  page_size: 10,
  action: '',
  user_keyword: '',
  success: null
})

const detailVisible = ref(false)
const currentRow = ref(null)

const initialOf = (row) => (row.user_name || row.username || '?').slice(0, 1)

const roleOf = (row) => {
  if (!row.username) return '登录失败'
  return row.username === 'admin' ? '管理员' : '用户'
}

const roleLabel = (role) => ({ admin: '管理员', teacher: '教师', student: '学生' })[role] || '学生'

const timePart = (t, index) => {
  if (!t) return '-'
  const [d, c] = t.split(' ')
  return index === 0 ? d : c || ''
}

const parseDetail = (row) => {
  if (!row?.detail) return {}
  try {
    return JSON.parse(row.detail)
  } catch (e) {
    return {}
  }
}

const fieldText = (fields) => {
  if (!fields || typeof fields !== 'object') return ''
  const names = Object.keys(fields).map((k) => FIELD_LABELS[k] || k)
  return names.length ? `（${names.join('、')}）` : ''
}

const sizeText = (size) => {
  if (size == null) return ''
  if (size < 1024) return `${size} B`
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`
  return `${(size / 1024 / 1024).toFixed(1)} MB`
}

// 把 detail JSON 翻成人话；失败时补一句失败原因
const describe = (row) => {
  const d = parseDetail(row)
  const failReason = row.success ? '' : `，原因：${d.reason || '未知'}`
  switch (row.action) {
    case 'auth_login':
      return `账号 ${d.username || row.username || '-'} 登录${failReason}`
    case 'auth_register':
      return `注册账号 ${d.username || '-'}（${roleLabel(d.role)}）`
    case 'user_profile_update':
      return `更新个人资料${fieldText(d)}`
    case 'user_password_change':
      return '修改了登录密码'
    case 'user_create':
      return `新增用户 ${d.username || ''}（${roleLabel(d.role)}）`
    case 'user_update':
      return `修改用户 #${d.target_id ?? '-'}${fieldText(d.fields)}`
    case 'user_delete':
      return `删除用户 #${d.target_id ?? '-'}`
    case 'user_import':
      return `批量导入账号「${d.filename || '-'}」：成功 ${d.imported ?? 0} 个，跳过 ${d.skipped ?? 0} 行`
    case 'setting_registration_update':
      return d.enabled ? '开启自助注册' : '关闭自助注册'
    case 'booking_create': {
      const lab = d.lab_name || `实验室 #${d.lab_id ?? '-'}`
      const time = `${d.date || '-'} ${d.start_time || '?'}-${d.end_time || '?'}`
      const id = d.reservation_id ? `，预约号 #${d.reservation_id}` : ''
      return `预约「${lab}」${time}${id}${failReason}`
    }
    case 'booking_cancel':
      return `取消预约 #${d.reservation_id ?? '-'}${failReason}`
    case 'booking_audit':
      return `预约 #${d.reservation_id ?? '-'} 审核${d.result || '处理'}${failReason}`
    case 'file_upload':
      return `上传文件 ${d.original_name || '-'}${d.size != null ? `（${sizeText(d.size)}）` : ''}`
    case 'ai_chat': {
      const q = d.question ? `提问「${d.question}」` : 'AI 对话'
      return `${q}${d.stream ? '（流式）' : ''}${failReason}`
    }
    case 'lab_create':
      return `新增实验室「${d.name || '-'}」${d.location ? `，位置 ${d.location}` : ''}`
    case 'lab_update':
      return `修改实验室 #${d.lab_id ?? '-'}${fieldText(d.fields)}`
    case 'lab_delete':
      return `删除实验室 #${d.lab_id ?? '-'}`
    case 'equipment_create':
      return `新增设备「${d.name || '-'}」，所属实验室 #${d.lab_id ?? '-'}`
    case 'equipment_update':
      return `修改设备 #${d.equipment_id ?? '-'}${fieldText(d.fields)}`
    case 'equipment_delete':
      return `删除设备 #${d.equipment_id ?? '-'}`
    case 'holiday_create':
      return `新增假期「${d.name || '-'}」${d.start_date || '?'} 至 ${d.end_date || '?'}`
    case 'holiday_update':
      return `修改假期 #${d.holiday_id ?? '-'}${fieldText(d.fields)}`
    case 'holiday_delete':
      return `删除假期 #${d.holiday_id ?? '-'}`
    case 'course_import':
      return `导入课表「${d.filename || '-'}」：新增 ${d.imported ?? 0} 条，更新 ${d.updated ?? 0} 条，跳过 ${d.skipped ?? 0} 行`
    case 'course_create': {
      const periods = Array.isArray(d.periods) ? d.periods.map((p) => `第${p}节`).join('、') : ''
      const roomCount = Array.isArray(d.lab_ids) ? d.lab_ids.length : 0
      return `录入课表「${d.course_name || '-'}」${periods}，${roomCount} 个课室，${d.start_date || '?'} 至 ${d.end_date || '?'}`
    }
    case 'course_delete':
      return `删除课表 #${d.course_id ?? '-'}${failReason}`
    case 'course_clear_lab':
      return `清空实验室 #${d.lab_id ?? '-'} 的课表占用，共 ${d.deleted ?? 0} 条`
    case 'course_clear_all':
      return `清空全部课表占用，共 ${d.deleted ?? 0} 条`
    case 'course_period_update': {
      const items = Array.isArray(d.items) ? d.items : []
      const text = items.map((it) => `第${it.period}节 ${it.start_time}-${it.end_time}`).join('，')
      return `调整节次时间：${text || '-'}`
    }
    default:
      return row.detail || '-'
  }
}

const prettyDetail = computed(() => {
  const d = parseDetail(currentRow.value)
  return Object.keys(d).length ? JSON.stringify(d, null, 2) : currentRow.value?.detail || ''
})

const loadStats = async () => {
  const res = await getOperationLogStatsApi()
  if (res.code === 200) stats.value = res.data
}

const loadData = async () => {
  loading.value = true
  try {
    const params = {
      page: query.page,
      page_size: query.page_size,
      action: query.action || undefined,
      user_keyword: query.user_keyword || undefined,
      success: query.success === null ? undefined : query.success
    }
    if (dateRange.value?.length === 2) {
      params.start_date = dateRange.value[0]
      params.end_date = dateRange.value[1]
    }
    const res = await getOperationLogListApi(params)
    if (res.code === 200) {
      tableData.value = res.data.list
      total.value = res.data.total
    }
    await loadStats()
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  query.page = 1
  loadData()
}

const handleReset = () => {
  query.action = ''
  query.user_keyword = ''
  query.success = null
  dateRange.value = []
  handleSearch()
}

const showDetail = (row) => {
  currentRow.value = row
  detailVisible.value = true
}

onMounted(loadData)
</script>

<style scoped>
.log-page {
  height: 100%;
}

.card-header {
  display: flex;
  align-items: baseline;
  gap: 12px;
  font-weight: 600;
}

.card-tip {
  font-size: 12px;
  font-weight: normal;
  color: #909399;
}

/* 概览 */
.stat-row {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 12px;
  margin-bottom: 16px;
}

.stat-box {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 16px;
  border: 1px solid #ebeef5;
  border-radius: 10px;
  background: #fafcff;
}

.stat-icon {
  width: 38px;
  height: 38px;
  border-radius: 9px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.stat-icon.blue {
  background: #ecf5ff;
  color: #409eff;
}

.stat-icon.red {
  background: #fef0f0;
  color: #f56c6c;
}

.stat-icon.green {
  background: #f0f9eb;
  color: #67c23a;
}

.stat-icon.orange {
  background: #fdf6ec;
  color: #e6a23c;
}

.stat-value {
  font-size: 22px;
  font-weight: 600;
  color: #303133;
  line-height: 1.2;
}

.stat-value.danger {
  color: #f56c6c;
}

.stat-label {
  font-size: 12px;
  color: #909399;
  margin-top: 2px;
}

/* 筛选 */
.filter-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 16px;
}

.filter-bar .el-button + .el-button {
  margin-left: 0;
}

/* 表格 */
.time-cell {
  line-height: 1.4;
}

.time-date {
  font-size: 13px;
  color: #606266;
}

.time-clock {
  font-size: 12px;
  color: #909399;
  font-family: Consolas, Monaco, monospace;
}

.user-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.user-avatar {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #ecf5ff;
  color: #409eff;
  font-size: 13px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}

.user-text {
  min-width: 0;
  line-height: 1.35;
}

.user-line {
  display: flex;
  align-items: baseline;
  gap: 6px;
  min-width: 0;
}

.user-name {
  font-size: 13px;
  color: #303133;
}

.user-account {
  font-size: 11px;
  color: #909399;
  font-family: Consolas, Monaco, monospace;
}

.user-role {
  font-size: 11px;
  color: #c0c4cc;
}

.action-cell {
  display: flex;
  flex-direction: column;
  gap: 3px;
  line-height: 1.3;
}

.action-badge {
  display: inline-block;
  width: fit-content;
  padding: 2px 8px;
  border-radius: 4px;
  border: 1px solid;
  font-size: 12px;
}

.action-code {
  font-size: 11px;
  color: #b4b9c4;
  font-family: Consolas, Monaco, monospace;
}

.detail-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.detail-text {
  flex: 1;
  font-size: 13px;
  color: #606266;
  line-height: 1.5;
  display: -webkit-box;
  -webkit-line-clamp: 2;
  -webkit-box-orient: vertical;
  overflow: hidden;
}

.detail-text.detail-fail {
  color: #f56c6c;
}

.ip-text {
  font-size: 12px;
  color: #909399;
  font-family: Consolas, Monaco, monospace;
}

.pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

/* 弹窗 */
.dialog-summary {
  padding: 12px 14px;
  border-radius: 8px;
  background: #f2f8ff;
  border-left: 3px solid #409eff;
  color: #303133;
  font-size: 14px;
  line-height: 1.6;
  margin-bottom: 14px;
}

.dialog-summary.fail {
  background: #fef0f0;
  border-left-color: #f56c6c;
  color: #f56c6c;
}

.dialog-meta {
  margin-bottom: 14px;
}

.raw-title {
  font-size: 13px;
  color: #909399;
  margin-bottom: 8px;
}

.detail-json {
  max-height: 300px;
  overflow: auto;
  margin: 0;
  padding: 12px 14px;
  background: #f6f8fa;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  font-family: Consolas, Monaco, monospace;
  font-size: 12px;
  line-height: 1.7;
  color: #303133;
  white-space: pre-wrap;
  word-break: break-all;
}

@media (max-width: 1200px) {
  .stat-row {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}
</style>
