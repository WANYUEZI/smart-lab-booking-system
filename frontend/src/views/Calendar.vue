<template>
  <div class="calendar-page">
    <el-card class="main-card">
      <template #header>
        <div class="card-header">
          <div class="title-wrap">
            <span class="title">预约月历</span>
            <span class="card-tip">按大节查看课表占用与预约情况，点日期直接预约</span>
          </div>
          <div class="legend">
            <span class="legend-item"><i class="dot free"></i>空闲</span>
            <span class="legend-item"><i class="dot booked"></i>预约多</span>
            <span class="legend-item"><i class="dot course"></i>课多</span>
          </div>
        </div>
      </template>

      <el-alert
        type="info"
        :closable="false"
        show-icon
        title="重要：节次均指大节（第 1-6 大节），不是小节；预约与课表占用均按大节计算。"
        class="notice"
      />

      <div class="lab-bar">
        <span class="lab-label">当前课室：</span>
        <el-button
          v-for="lab in labs"
          :key="lab.id"
          size="small"
          :type="lab.id === currentLabId ? 'primary' : 'default'"
          class="lab-chip"
          @click="handleLabChange(lab.id)"
        >
          {{ lab.name }}
        </el-button>
        <el-empty v-if="labs.length === 0" description="暂无实验室" :image-size="60" />
      </div>

      <div v-loading="loading" class="month-wrap">
        <div class="month-toolbar">
          <div class="month-nav">
            <el-button circle size="small" @click="changeMonth(-1)">
              <el-icon><ArrowLeft /></el-icon>
            </el-button>
            <el-button circle size="small" @click="changeMonth(1)">
              <el-icon><ArrowRight /></el-icon>
            </el-button>
            <el-button size="small" @click="goToday">今天</el-button>
          </div>
          <div class="month-title">{{ year }}年{{ month }}月</div>
          <div class="month-sub">
            课表 {{ monthStats.courseDays }} 天 · 预约 {{ monthStats.bookedDays }} 天
          </div>
        </div>

        <div class="week-row">
          <div v-for="text in WEEKDAYS" :key="text" class="week-cell">{{ text }}</div>
        </div>

        <div class="day-grid">
          <div
            v-for="(cell, index) in cells"
            :key="index"
            class="day-cell"
            :class="cellClass(cell)"
            @click="openDay(cell)"
          >
            <template v-if="!cell.blank">
              <div class="day-head">
                <span class="day-num" :class="{ today: cell.date === todayStr }">{{ cell.day }}</span>
                <el-tag v-if="cell.holiday_name" size="small" type="danger" effect="plain">假</el-tag>
              </div>
              <div v-if="cell.courses.length" class="day-line course-line">
                课：{{ courseBrief(cell) }}
              </div>
              <div v-if="cell.approved_count || cell.pending_count" class="day-line booked-line">
                预约 {{ reservationBrief(cell) }}
              </div>
              <div v-if="cell.holiday_name" class="day-line holiday-line">放假</div>
              <div v-else-if="!cell.courses.length && !cell.approved_count && !cell.pending_count" class="day-line free-line">
                空闲
              </div>
            </template>
          </div>
        </div>
      </div>
    </el-card>

    <el-card class="mine-card">
      <template #header>
        <div class="card-header">
          <div class="title-wrap">
            <span class="title small">我的已通过预约</span>
            <span class="card-tip">列出日期、课室、大节、人数和事由</span>
          </div>
          <el-button size="small" @click="loadMine">刷新</el-button>
        </div>
      </template>
      <el-table v-loading="mineLoading" :data="mineList" border stripe size="small">
        <el-table-column prop="date" label="日期" width="120" />
        <el-table-column label="课室" min-width="140">
          <template #default="{ row }">{{ row.lab_name || `实验室 #${row.lab_id}` }}</template>
        </el-table-column>
        <el-table-column label="时段（大节）" min-width="170">
          <template #default="{ row }">{{ row.start_time }}-{{ row.end_time }}</template>
        </el-table-column>
        <el-table-column label="人数" width="80">
          <template #default="{ row }">{{ row.people_count || 1 }}</template>
        </el-table-column>
        <el-table-column label="事由" min-width="180">
          <template #default="{ row }">{{ row.remark || '-' }}</template>
        </el-table-column>
        <el-table-column label="门禁密码" width="110">
          <template #default="{ row }">
            <span v-if="row.access_password" class="access-pwd">{{ row.access_password }}</span>
            <span v-else class="empty-text">未设置</span>
          </template>
        </el-table-column>
      </el-table>
      <el-empty v-if="!mineLoading && mineList.length === 0" description="暂无已通过的预约" :image-size="70" />
    </el-card>

    <!-- 某天预约弹窗 -->
    <el-dialog v-model="dayVisible" :title="`预约 ${currentDay?.date || ''}`" width="620px">
      <div v-if="currentDay" class="day-dialog">
        <div class="dialog-lab">
          <span>课室：</span><b>{{ currentLab?.name }}</b>
          <span class="capacity">人数上限：{{ currentLab?.capacity || '不限' }} 人</span>
        </div>
        <el-alert
          v-if="currentDay.holiday_name"
          type="warning"
          :closable="false"
          show-icon
          :title="`当天为「${currentDay.holiday_name}」放假期间，不能预约`"
          class="notice"
        />

        <div class="section-title">预约对象</div>
        <el-select
          v-model="selectedEquipmentId"
          clearable
          placeholder="整间实验室（不限设备）"
          style="width: 100%"
          class="equipment-select"
        >
          <el-option :value="null" label="整间实验室（不限设备）" />
          <el-option
            v-for="eq in equipmentOptions"
            :key="eq.id"
            :label="`${eq.name}${eq.spec ? `（${eq.spec}）` : ''}`"
            :value="eq.id"
          />
        </el-select>

        <div class="section-title">
          节次：第 1-6 大节（可多选，非小节）
          <span class="section-hint">连续大节合并为一条预约，课间休息时段也一并占用</span>
        </div>
        <div class="period-list">
          <div
            v-for="item in periodStates"
            :key="item.period"
            class="period-item"
            :class="[item.state, { selected: selectedPeriods.includes(item.period), disabled: item.disabled }]"
            @click="togglePeriod(item)"
          >
            <el-checkbox
              :model-value="selectedPeriods.includes(item.period)"
              :disabled="item.disabled"
              class="period-check"
            />
            <span class="period-name">第{{ item.period }}大节</span>
            <span class="period-time">{{ item.start_time }}-{{ item.end_time }}</span>
            <div class="period-detail">
              <template v-if="item.state === 'course'">
                <el-tag size="small" type="warning" effect="plain">课多</el-tag>
                <span class="detail-text">{{ item.courseText }}</span>
              </template>
              <template v-else-if="item.state === 'booked'">
                <el-tag size="small" type="primary" effect="plain">预约多</el-tag>
                <span class="detail-text">{{ item.bookedText }}</span>
              </template>
              <template v-else>
                <el-tag size="small" type="success" effect="plain">空闲</el-tag>
                <span class="detail-text">可预约</span>
              </template>
            </div>
          </div>
        </div>

        <el-form label-width="80px" class="day-form">
          <el-form-item label="人数" required>
            <el-input-number v-model="peopleCount" :min="1" :max="currentLab?.capacity || 999" />
            <span class="form-tip">不得超过当前课室人数上限</span>
          </el-form-item>
          <el-form-item label="预约事由" required>
            <el-input
              v-model="reason"
              type="textarea"
              :rows="3"
              maxlength="200"
              show-word-limit
              placeholder="如：招就部发放毕业生推荐表"
            />
          </el-form-item>
        </el-form>

        <div class="section-title">当日概况</div>
        <div class="day-summary">
          <div v-if="currentDay.courses.length" class="summary-line">
            <span class="summary-label">课表：</span>
            <el-tag
              v-for="course in currentDay.courses"
              :key="`c-${course.period}`"
              size="small"
              type="warning"
              effect="plain"
              class="summary-tag"
            >
              {{ course.period }}大节 课多：{{ course.course_name }}{{ course.teacher ? `（${course.teacher}）` : '' }}
            </el-tag>
          </div>
          <div v-if="currentDay.reservations.length" class="summary-line">
            <span class="summary-label">预约：</span>
            <el-tag
              v-for="res in currentDay.reservations"
              :key="`r-${res.id}`"
              size="small"
              type="primary"
              effect="plain"
              class="summary-tag"
            >
              {{ res.start_time }}-{{ res.end_time }} {{ res.status === 1 ? '已通过' : '待审核' }}
              {{ res.equipment_name ? `· ${res.equipment_name}` : '· 整间' }} {{ res.people_count }} 人
            </el-tag>
          </div>
          <div v-if="!currentDay.courses.length && !currentDay.reservations.length" class="summary-empty">
            当天没有课表占用，也没有预约，整天空闲。
          </div>
        </div>
      </div>

      <template #footer>
        <el-button @click="dayVisible = false">取消</el-button>
        <el-button type="primary" :loading="submitting" @click="handleSubmit">提交预约</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import { ElMessage } from 'element-plus'
import { getStudentLabDetailApi, getStudentLabListApi } from '@/api/lab'
import { getCalendarMonthApi } from '@/api/calendar'
import { createReservationApi, getReservationListApi } from '@/api/reservation'

const WEEKDAYS = ['周一', '周二', '周三', '周四', '周五', '周六', '周日']
const today = new Date()
const todayStr = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`

const labs = ref([])
const currentLabId = ref(null)
const year = ref(today.getFullYear())
const month = ref(today.getMonth() + 1)
const monthDays = ref([])
const periods = ref([])
const loading = ref(false)
const mineLoading = ref(false)
const mineList = ref([])

const currentLab = computed(() => labs.value.find((lab) => lab.id === currentLabId.value))

const monthStats = computed(() => {
  let courseDays = 0
  let bookedDays = 0
  monthDays.value.forEach((d) => {
    if (d.courses?.length) courseDays += 1
    if (d.approved_count || d.pending_count) bookedDays += 1
  })
  return { courseDays, bookedDays }
})

const cells = computed(() => {
  const first = new Date(year.value, month.value - 1, 1)
  const lead = (first.getDay() + 6) % 7
  const daysInMonth = new Date(year.value, month.value, 0).getDate()
  const total = Math.ceil((lead + daysInMonth) / 7) * 7
  const map = {}
  monthDays.value.forEach((d) => {
    map[d.date] = d
  })
  const list = []
  for (let i = 0; i < total; i += 1) {
    const day = i - lead + 1
    if (day < 1 || day > daysInMonth) {
      list.push({ blank: true, key: `b-${i}` })
      continue
    }
    const dateStr = `${year.value}-${String(month.value).padStart(2, '0')}-${String(day).padStart(2, '0')}`
    const data = map[dateStr] || {
      date: dateStr,
      weekday: new Date(year.value, month.value - 1, day).getDay() || 7,
      courses: [],
      reservations: [],
      approved_count: 0,
      pending_count: 0,
      approved_people: 0,
      holiday_name: null
    }
    list.push({ ...data, day, key: dateStr })
  }
  return list
})

const courseBrief = (cell) => {
  const parts = cell.courses.slice(0, 2).map((c) => `${c.period}大节 ${c.course_name}`)
  const more = cell.courses.length > 2 ? ` 等${cell.courses.length}门` : ''
  return parts.join('，') + more
}

const reservationBrief = (cell) => {
  const list = cell.reservations || []
  if (!list.length) return ''

  // 把预约时段换算成大节编号；时间对不上配置时退回显示具体时间
  const periodSet = new Set()
  let fallback = ''
  list.forEach((r) => {
    const hit = periods.value.filter(
      (p) => p.start_time < r.end_time && p.end_time > r.start_time
    )
    if (hit.length) hit.forEach((p) => periodSet.add(p.period))
    else if (!fallback) fallback = `${r.start_time}-${r.end_time}`
  })
  if (!periodSet.size) return fallback

  const nums = [...periodSet].sort((a, b) => a - b)
  const ranges = []
  let start = nums[0]
  let prev = nums[0]
  nums.slice(1).forEach((n) => {
    if (n === prev + 1) {
      prev = n
    } else {
      ranges.push([start, prev])
      start = n
      prev = n
    }
  })
  ranges.push([start, prev])
  return ranges
    .map(([a, b]) => (a === b ? `第${a}大节` : `第${a}-${b}大节`))
    .join('、')
}

const cellClass = (cell) => {
  if (cell.blank) return 'blank'
  return {
    'has-course': cell.courses?.length > 0,
    'has-booked': cell.approved_count + cell.pending_count > 0,
    holiday: !!cell.holiday_name,
    past: cell.date < todayStr,
    today: cell.date === todayStr
  }
}

const loadLabs = async () => {
  const res = await getStudentLabListApi({ page: 1, page_size: 100 })
  if (res.code === 200) {
    labs.value = res.data.list || []
    if (!currentLabId.value && labs.value.length) currentLabId.value = labs.value[0].id
  }
}

const loadMonth = async () => {
  if (!currentLabId.value) return
  loading.value = true
  try {
    const res = await getCalendarMonthApi({
      lab_id: currentLabId.value,
      year: year.value,
      month: month.value
    })
    if (res.code === 200) {
      monthDays.value = res.data.days || []
      periods.value = res.data.periods || []
    }
  } finally {
    loading.value = false
  }
}

const handleLabChange = (labId) => {
  currentLabId.value = labId
  loadMonth()
}

const changeMonth = (offset) => {
  const next = new Date(year.value, month.value - 1 + offset, 1)
  year.value = next.getFullYear()
  month.value = next.getMonth() + 1
  loadMonth()
}

const goToday = () => {
  year.value = today.getFullYear()
  month.value = today.getMonth() + 1
  loadMonth()
}

const loadMine = async () => {
  mineLoading.value = true
  try {
    const res = await getReservationListApi({ page: 1, page_size: 10, mine: true, status: 1 })
    if (res.code === 200) mineList.value = res.data.list || []
  } finally {
    mineLoading.value = false
  }
}

// 某天弹窗
const dayVisible = ref(false)
const currentDay = ref(null)
const selectedPeriods = ref([])
const peopleCount = ref(1)
const reason = ref('')
const submitting = ref(false)
const equipmentOptions = ref([])
const selectedEquipmentId = ref(null)

const loadEquipments = async () => {
  equipmentOptions.value = []
  if (!currentLabId.value) return
  const res = await getStudentLabDetailApi(currentLabId.value)
  if (res.code === 200) {
    equipmentOptions.value = (res.data.equipments || []).filter((eq) => eq.status === 1)
  }
}

const periodStates = computed(() => {
  if (!currentDay.value) return []
  return periods.value.map((p) => {
    const course = currentDay.value.courses.find((c) => c.period === p.period)
    const overlap = currentDay.value.reservations.filter(
      (r) => p.start_time < r.end_time && p.end_time > r.start_time
    )
    // 整间预约会挡住所有设备；设备预约只挡同一台设备，没选设备时不挡整间预约判断
    const booked = overlap.filter((r) =>
      selectedEquipmentId.value
        ? r.equipment_id === null || r.equipment_id === selectedEquipmentId.value
        : r.equipment_id === null
    )
    let state = 'free'
    if (course) state = 'course'
    else if (booked.length) state = 'booked'
    const disabled =
      !!course ||
      booked.length > 0 ||
      !!currentDay.value.holiday_name ||
      currentDay.value.date < todayStr
    return {
      period: p.period,
      start_time: p.start_time,
      end_time: p.end_time,
      state,
      disabled,
      courseText: course ? `${course.course_name}${course.teacher ? `（${course.teacher}）` : ''}` : '',
      bookedText: booked.length
        ? booked
            .map(
              (r) =>
                `${r.start_time}-${r.end_time} ${r.equipment_name || '整间'} ${r.people_count}人`
            )
            .join('，')
        : ''
    }
  })
})

const openDay = async (cell) => {
  if (cell.blank) return
  if (cell.date < todayStr) {
    ElMessage.info('过去的日期不能预约')
    return
  }
  currentDay.value = cell
  selectedPeriods.value = []
  peopleCount.value = 1
  reason.value = ''
  selectedEquipmentId.value = null
  await loadEquipments()
  dayVisible.value = true
}

const togglePeriod = (item) => {
  if (item.disabled) {
    if (item.state === 'course') ElMessage.warning('该大节有课，不能预约')
    else if (item.state === 'booked') ElMessage.warning('该大节已有预约')
    return
  }
  const idx = selectedPeriods.value.indexOf(item.period)
  if (idx > -1) selectedPeriods.value.splice(idx, 1)
  else selectedPeriods.value.push(item.period)
}

const buildBlocks = () => {
  const sorted = [...selectedPeriods.value].sort((a, b) => a - b)
  const blocks = []
  sorted.forEach((period) => {
    const p = periods.value.find((item) => item.period === period)
    if (!p) return
    const last = blocks[blocks.length - 1]
    // 连续大节合并成一条预约：课间休息时段也一并占用，不再拆成两条
    if (last && period === last.periods[last.periods.length - 1] + 1) {
      last.end_time = p.end_time
      last.periods.push(period)
    } else {
      blocks.push({ start_time: p.start_time, end_time: p.end_time, periods: [period] })
    }
  })
  return blocks.map((b) => ({
    ...b,
    label:
      b.periods.length === 1
        ? `第${b.periods[0]}大节`
        : `第${b.periods[0]}-${b.periods[b.periods.length - 1]}大节`
  }))
}

const handleSubmit = async () => {
  if (!currentDay.value) return
  if (currentDay.value.holiday_name) return ElMessage.warning('放假期间不能预约')
  if (!selectedPeriods.value.length) return ElMessage.warning('请至少选择一个空闲大节')
  if (!reason.value.trim()) return ElMessage.warning('请填写预约事由')
  if (!peopleCount.value || peopleCount.value < 1) return ElMessage.warning('预约人数至少为 1 人')

  const blocks = buildBlocks()
  submitting.value = true
  let success = 0
  const errors = []
  try {
    for (const block of blocks) {
      try {
        const res = await createReservationApi({
          lab_id: currentLabId.value,
          equipment_id: selectedEquipmentId.value,
          date: currentDay.value.date,
          start_time: block.start_time,
          end_time: block.end_time,
          people_count: peopleCount.value,
          remark: reason.value.trim()
        })
        if (res.code === 200) success += 1
        else errors.push(`${block.label}：${res.message || '提交失败'}`)
      } catch (e) {
        errors.push(`${block.label}：${e?.response?.data?.message || e.message || '提交失败'}`)
      }
    }
    if (success) ElMessage.success(`已提交 ${success} 条预约，等待管理员审核`)
    if (errors.length) ElMessage.warning(errors.join('；'))
    if (success) {
      dayVisible.value = false
      await loadMonth()
      await loadMine()
    }
  } finally {
    submitting.value = false
  }
}

onMounted(async () => {
  await loadLabs()
  await loadMonth()
  await loadMine()
})
</script>

<style scoped>
.calendar-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.title-wrap {
  display: flex;
  align-items: baseline;
  gap: 12px;
  flex-wrap: wrap;
}

.title {
  font-size: 18px;
  font-weight: 600;
}

.title.small {
  font-size: 16px;
}

.card-tip {
  color: #909399;
  font-size: 13px;
}

.legend {
  display: flex;
  gap: 14px;
  font-size: 13px;
  color: #606266;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
}

.dot {
  width: 12px;
  height: 12px;
  border-radius: 3px;
  display: inline-block;
}

.dot.free {
  background: #f0f9eb;
  border: 1px solid #b3e19d;
}

.dot.booked {
  background: #ecf5ff;
  border: 1px solid #a0cfff;
}

.dot.course {
  background: #fdf6ec;
  border: 1px solid #f5dab1;
}

.notice {
  margin-bottom: 14px;
}

.lab-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.lab-label {
  color: #606266;
  font-size: 13px;
}

.lab-chip {
  margin-left: 0;
}

.month-wrap {
  border: 1px solid #e7ecf7;
  border-radius: 14px;
  padding: 16px;
  background: #fff;
  box-shadow: 0 6px 20px rgba(38, 60, 120, 0.04);
}

.month-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 14px;
}

.month-nav {
  display: flex;
  align-items: center;
  gap: 6px;
}

.month-title {
  font-size: 21px;
  font-weight: 600;
  color: #1f2a44;
  letter-spacing: 1px;
}

.month-sub {
  font-size: 13px;
  color: #8a93a8;
}

.week-row,
.day-grid {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
}

.week-row {
  border: 1px solid #ebeef5;
  border-bottom: none;
  border-radius: 8px 8px 0 0;
  overflow: hidden;
}

.week-cell {
  padding: 11px 0;
  text-align: center;
  font-size: 13px;
  font-weight: 600;
  color: #4a5876;
  background: linear-gradient(180deg, #f6f9ff 0%, #eff4ff 100%);
}

.day-grid {
  border-left: 1px solid #ebeef5;
  border-top: 1px solid #ebeef5;
  border-radius: 0 0 8px 8px;
  overflow: hidden;
}

.day-cell {
  min-height: 92px;
  border-right: 1px solid #ebeef5;
  border-bottom: 1px solid #ebeef5;
  padding: 6px 8px;
  background: #fff;
  cursor: pointer;
  transition: box-shadow 0.15s;
  overflow: hidden;
}

.day-cell:hover {
  box-shadow: inset 0 0 0 2px #409eff;
}

.day-cell.blank {
  background: #fafafa;
  cursor: default;
}

.day-cell.past {
  opacity: 0.55;
}

.day-cell.holiday {
  background: #fef0f0;
}

.day-cell.has-course {
  background: #fdf6ec;
}

.day-cell.has-booked {
  background: #ecf5ff;
}

.day-cell.has-course.has-booked {
  background: linear-gradient(135deg, #fdf6ec 0%, #fdf6ec 50%, #ecf5ff 50%, #ecf5ff 100%);
}

.day-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 4px;
}

.day-num {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
}

.day-num.today {
  color: #fff;
  background: #409eff;
  border-radius: 4px;
  padding: 0 5px;
}

.day-line {
  font-size: 11px;
  line-height: 1.5;
  margin-top: 2px;
  word-break: break-all;
}

.course-line {
  color: #b88230;
}

.booked-line {
  color: #337ecc;
}

.free-line {
  color: #67c23a;
}

.holiday-line {
  color: #f56c6c;
}

.mine-card .title {
  font-size: 16px;
}

.day-dialog {
  max-height: 60vh;
  overflow: auto;
  padding-right: 4px;
}

.dialog-lab {
  display: flex;
  align-items: center;
  gap: 8px;
  background: #f5f7fa;
  border-radius: 6px;
  padding: 8px 12px;
  margin-bottom: 12px;
  font-size: 14px;
}

.capacity {
  margin-left: auto;
  color: #909399;
  font-size: 13px;
}

.section-title {
  font-size: 14px;
  font-weight: 600;
  color: #303133;
  margin: 12px 0 8px;
}

.section-hint {
  font-size: 12px;
  font-weight: 400;
  color: #909399;
  margin-left: 8px;
}

.equipment-select {
  margin-bottom: 4px;
}

.period-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.period-item {
  display: flex;
  align-items: center;
  gap: 10px;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 8px 12px;
  cursor: pointer;
  background: #fff;
}

.period-item.free {
  border-color: #b3e19d;
}

.period-item.course {
  background: #fdf6ec;
  border-color: #f5dab1;
}

.period-item.booked {
  background: #ecf5ff;
  border-color: #a0cfff;
}

.period-item.selected {
  box-shadow: inset 0 0 0 2px #409eff;
}

.period-item.disabled {
  cursor: not-allowed;
}

.period-name {
  font-weight: 600;
  width: 72px;
  flex: none;
}

.period-check {
  pointer-events: none;
}

.period-time {
  color: #909399;
  font-size: 12px;
  width: 110px;
  flex: none;
}

.period-detail {
  display: flex;
  align-items: center;
  gap: 6px;
  flex-wrap: wrap;
  font-size: 12px;
  color: #606266;
}

.detail-text {
  word-break: break-all;
}

.day-form {
  margin-top: 12px;
}

.form-tip {
  margin-left: 8px;
  color: #909399;
  font-size: 12px;
}

.day-summary {
  background: #fafafa;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 10px 12px;
  font-size: 12px;
}

.summary-line {
  display: flex;
  align-items: flex-start;
  gap: 6px;
  flex-wrap: wrap;
  margin-bottom: 6px;
}

.summary-label {
  color: #606266;
  flex: none;
}

.summary-tag {
  margin: 0;
}

.summary-empty {
  color: #909399;
}

.access-pwd {
  font-family: Consolas, Monaco, monospace;
  color: #409eff;
}

.empty-text {
  color: #c0c4cc;
}
</style>
