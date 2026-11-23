<template>
  <el-card class="course-page">
    <template #header>
      <div class="card-header">
        <div>
          <span class="title">课表导入（Excel / CSV）</span>
          <span class="card-tip">
            已导入（共 {{ total }} 条，第 {{ query.page }} / {{ totalPages }} 页）
          </span>
        </div>
        <div class="header-actions">
          <el-button :loading="exporting" @click="handleExport">导出课表 CSV</el-button>
          <el-button @click="openImport">导入课表</el-button>
          <el-button @click="openManual">课表录入</el-button>
          <el-button @click="openPeriodSettings">节次时间设置</el-button>
          <el-button type="danger" plain @click="handleClearAll">清空全部课表占用</el-button>
        </div>
      </div>
    </template>

    <!-- 筛选 -->
    <div class="filter-bar">
      <el-select v-model="query.lab_id" placeholder="全部课室" clearable filterable style="width: 180px">
        <el-option v-for="lab in labs" :key="lab.id" :label="lab.name" :value="lab.id" />
      </el-select>
      <el-select v-model="query.weekday" placeholder="全部星期" clearable style="width: 130px">
        <el-option v-for="(text, value) in WEEKDAY_TEXT" :key="value" :label="text" :value="Number(value)" />
      </el-select>
      <el-select v-model="query.period" placeholder="全部节次" clearable style="width: 170px">
        <el-option v-for="(time, value) in periodTimes" :key="value" :label="`第${value}节 ${time[0]}-${time[1]}`" :value="Number(value)" />
      </el-select>
      <el-input
        v-model="query.keyword"
        placeholder="课程关键字"
        clearable
        style="width: 160px"
        @keyup.enter="handleSearch"
        @clear="handleSearch"
      />
      <el-input
        v-model="query.teacher"
        placeholder="教师关键字"
        clearable
        style="width: 140px"
        @keyup.enter="handleSearch"
        @clear="handleSearch"
      />
      <el-select v-model="query.page_size" placeholder="每页条数" style="width: 110px" @change="handleSearch">
        <el-option label="每页 10 条" :value="10" />
        <el-option label="每页 25 条" :value="25" />
        <el-option label="每页 50 条" :value="50" />
      </el-select>
      <el-button type="primary" @click="handleSearch">筛选</el-button>
      <el-button @click="handleReset">重置</el-button>
    </div>

    <!-- 列表 -->
    <el-table v-loading="loading" :data="tableData" border stripe style="width: 100%">
      <template #empty>
        <div class="table-empty">还没有课表占用，点右上角「导入课表」或「课表录入」开始</div>
      </template>
      <el-table-column label="实验室" min-width="150">
        <template #default="{ row }">
          <span class="lab-name">{{ row.lab_name || `实验室 #${row.lab_id}` }}</span>
        </template>
      </el-table-column>
      <el-table-column label="星期" width="90">
        <template #default="{ row }">{{ WEEKDAY_TEXT[row.weekday] || row.weekday }}</template>
      </el-table-column>
      <el-table-column label="节次 / 时间" width="190">
        <template #default="{ row }">
          <el-tag size="small" type="info" effect="plain">第{{ row.period }}节</el-tag>
          <span class="time-text">{{ row.time_range }}</span>
        </template>
      </el-table-column>
      <el-table-column label="开始日期" width="120" prop="start_date" />
      <el-table-column label="结束日期" width="120" prop="end_date" />
      <el-table-column label="课程" min-width="160" prop="course_name" show-overflow-tooltip />
      <el-table-column label="任课老师" width="120">
        <template #default="{ row }">{{ row.teacher || '-' }}</template>
      </el-table-column>
      <el-table-column label="来源" width="90">
        <template #default="{ row }">
          <el-tag size="small" :type="row.source === 'import' ? 'success' : 'warning'" effect="plain">
            {{ row.source === 'import' ? '导入' : '录入' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="80" fixed="right">
        <template #default="{ row }">
          <el-button link type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <el-pagination
      v-if="total > 0"
      class="pager"
      background
      layout="total, prev, pager, next, jumper"
      :total="total"
      :page-size="query.page_size"
      :current-page="query.page"
      @current-change="handlePageChange"
    />

    <!-- 导入弹窗 -->
    <el-dialog v-model="importVisible" title="导入课表（Excel / CSV）" width="640px">
      <div class="tip-box">
        <div class="tip-title">列含关键字即可：课室、星期几、节次、开始日期、结束日期、课程名称、任课老师（可选）。</div>
        <div class="tip-line">
          每行可填写不同的生效区间；仅在该区间内，对应星期 + 节次在对应课室显示为课表占用。
        </div>
        <div class="tip-line">日期支持 YYYY-MM-DD、YYYY/M/D 等，Excel 日期单元格可直接识别。</div>
        <div class="tip-line">课室写实验室名称即可（如「致用楼517」），写编号（如 517）也能匹配唯一实验室。</div>
      </div>

      <div class="example-box">
        <div class="example-title">示例 CSV</div>
        <pre>课室,星期几,节次,开始日期,结束日期,课程名称,任课老师
524,周一,1,2025-09-01,2026-01-15,高等数学,张老师
523,星期三,2-3,2025-09-01,2025-12-31,实验课,李老师</pre>
      </div>

      <el-upload
        ref="uploadRef"
        :auto-upload="false"
        :limit="1"
        accept=".csv,.xlsx,.xlsm"
        :on-change="handleFileChange"
        :on-remove="handleFileRemove"
        :on-exceed="handleExceed"
      >
        <el-button type="primary" plain>选择文件</el-button>
        <template #tip>
          <div class="el-upload__tip">支持 .csv、.xlsx、.xlsm，单次导入一个文件</div>
        </template>
      </el-upload>

      <div v-if="importResult" class="result-box">
        <div>
          新增 <b class="green">{{ importResult.imported }}</b> 条，覆盖更新
          <b class="orange">{{ importResult.updated }}</b> 条，跳过
          <b class="red">{{ importResult.skipped }}</b> 行
        </div>
        <ul v-if="importResult.errors?.length" class="error-list">
          <li v-for="(err, index) in importResult.errors" :key="index">{{ err }}</li>
        </ul>
      </div>

      <template #footer>
        <el-button @click="importVisible = false">关闭</el-button>
        <el-button type="primary" :loading="importing" @click="handleImport">导入</el-button>
      </template>
    </el-dialog>

    <!-- 手动录入弹窗 -->
    <el-dialog v-model="manualVisible" title="课表录入（手动）" width="600px">
      <div class="tip-box">
        在生效日期范围内，按所选星期 + 大节次在对应课室生成课表占用；同一课室、星期、节次、生效区间已存在时，会覆盖课程名与教师。
      </div>

      <el-form :model="manualForm" label-width="100px" class="manual-form">
        <el-form-item label="课室" required>
          <el-checkbox-group v-model="manualForm.lab_ids">
            <el-checkbox v-for="lab in labs" :key="lab.id" :value="lab.id">{{ lab.name }}</el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        <el-form-item label="生效日期" required>
          <el-date-picker
            v-model="manualForm.start_date"
            type="date"
            placeholder="开始日期"
            value-format="YYYY-MM-DD"
            style="width: 180px"
          />
          <span class="range-sep">至</span>
          <el-date-picker
            v-model="manualForm.end_date"
            type="date"
            placeholder="结束日期"
            value-format="YYYY-MM-DD"
            style="width: 180px"
          />
        </el-form-item>
        <el-form-item label="星期" required>
          <el-select v-model="manualForm.weekday" placeholder="选择星期" style="width: 180px">
            <el-option v-for="(text, value) in WEEKDAY_TEXT" :key="value" :label="text" :value="Number(value)" />
          </el-select>
        </el-form-item>
        <el-form-item label="节次 / 大节" required>
          <el-checkbox-group v-model="manualForm.periods">
            <el-checkbox v-for="(time, value) in periodTimes" :key="value" :value="Number(value)">
              第{{ value }}节
              <span class="period-time">{{ time[0] }}-{{ time[1] }}</span>
            </el-checkbox>
          </el-checkbox-group>
        </el-form-item>
        <el-form-item label="课程名称" required>
          <el-input v-model="manualForm.course_name" placeholder="如：高等数学" maxlength="50" />
        </el-form-item>
        <el-form-item label="任课教师">
          <el-input v-model="manualForm.teacher" placeholder="选填，如：张老师" maxlength="30" />
        </el-form-item>
      </el-form>

      <template #footer>
        <el-button @click="manualVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleManualSubmit">确定录入</el-button>
      </template>
    </el-dialog>

    <!-- 节次时间设置 -->
    <el-dialog v-model="periodVisible" title="节次时间设置" width="520px">
      <div class="tip-box">
        这里的时间决定「第几节」在预约里对应哪个时段，也决定课表占用的拦截范围。
        保存后立即生效，6 个节次需全部填写，且前后节次时间不能重叠。
      </div>
      <div class="period-setting-list">
        <div v-for="item in periodForm" :key="item.period" class="period-setting-row">
          <span class="period-label">第{{ item.period }}节</span>
          <el-time-picker
            v-model="item.start_time"
            format="HH:mm"
            value-format="HH:mm"
            placeholder="开始"
            style="width: 130px"
          />
          <span class="range-sep">至</span>
          <el-time-picker
            v-model="item.end_time"
            format="HH:mm"
            value-format="HH:mm"
            placeholder="结束"
            style="width: 130px"
          />
        </div>
      </div>
      <template #footer>
        <el-button @click="periodVisible = false">取消</el-button>
        <el-button type="primary" :loading="periodSaving" @click="handlePeriodSave">保存</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getStudentLabListApi } from '@/api/lab'
import {
  clearAllCourseApi,
  createCourseApi,
  deleteCourseApi,
  exportCourseCsv,
  getCourseListApi,
  getCoursePeriodsApi,
  importCourseApi,
  updateCoursePeriodsApi
} from '@/api/course'

// 节次时间以后端 /course/periods 为准，这里只是首屏兜底（与后端默认值一致）
const DEFAULT_PERIOD_TIMES = {
  1: ['08:00', '09:40'],
  2: ['10:00', '11:40'],
  3: ['14:00', '15:40'],
  4: ['16:00', '17:40'],
  5: ['19:00', '20:40'],
  6: ['20:50', '22:30']
}
const WEEKDAY_TEXT = { 1: '周一', 2: '周二', 3: '周三', 4: '周四', 5: '周五', 6: '周六', 7: '周日' }

const periodTimes = ref({ ...DEFAULT_PERIOD_TIMES })

const loading = ref(false)
const exporting = ref(false)
const importing = ref(false)
const saving = ref(false)
const labs = ref([])
const tableData = ref([])
const total = ref(0)

const query = reactive({
  page: 1,
  page_size: 25,
  lab_id: null,
  weekday: null,
  period: null,
  keyword: '',
  teacher: ''
})

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / query.page_size)))

const loadLabs = async () => {
  const res = await getStudentLabListApi({ page: 1, page_size: 100 })
  if (res.code === 200) labs.value = res.data.list || []
}

const loadPeriods = async () => {
  const res = await getCoursePeriodsApi()
  if (res.code === 200) {
    const map = { ...DEFAULT_PERIOD_TIMES }
    res.data.forEach((item) => {
      map[item.period] = [item.start_time, item.end_time]
    })
    periodTimes.value = map
  }
}

const loadData = async () => {
  loading.value = true
  try {
    const res = await getCourseListApi({
      page: query.page,
      page_size: query.page_size,
      lab_id: query.lab_id || undefined,
      weekday: query.weekday || undefined,
      period: query.period || undefined,
      keyword: query.keyword || undefined,
      teacher: query.teacher || undefined
    })
    if (res.code === 200) {
      tableData.value = res.data.list
      total.value = res.data.total
    }
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  query.page = 1
  loadData()
}

const handleReset = () => {
  Object.assign(query, { page: 1, lab_id: null, weekday: null, period: null, keyword: '', teacher: '' })
  loadData()
}

const handlePageChange = (page) => {
  query.page = page
  loadData()
}

// 导出
const handleExport = async () => {
  exporting.value = true
  try {
    await exportCourseCsv()
    ElMessage.success('课表已导出')
  } catch (e) {
    ElMessage.error(e.message || '导出失败')
  } finally {
    exporting.value = false
  }
}

// 导入
const importVisible = ref(false)
const importFile = ref(null)
const importResult = ref(null)
const uploadRef = ref(null)

const openImport = () => {
  importFile.value = null
  importResult.value = null
  importVisible.value = true
  uploadRef.value?.clearFiles()
}

const handleFileChange = (file) => {
  importFile.value = file.raw
  importResult.value = null
}

const handleFileRemove = () => {
  importFile.value = null
}

const handleExceed = (files) => {
  uploadRef.value?.clearFiles()
  const file = files[0]
  uploadRef.value?.handleStart(file)
  importFile.value = file
  importResult.value = null
}

const handleImport = async () => {
  if (!importFile.value) {
    ElMessage.warning('请先选择要导入的文件')
    return
  }
  importing.value = true
  try {
    const formData = new FormData()
    formData.append('file', importFile.value)
    const res = await importCourseApi(formData)
    if (res.code === 200) {
      importResult.value = res.data
      const hasError = res.data.skipped > 0
      ElMessage[hasError ? 'warning' : 'success'](
        `导入完成：新增 ${res.data.imported} 条，更新 ${res.data.updated} 条，跳过 ${res.data.skipped} 行`
      )
      handleSearch()
    }
  } catch (e) {
    importResult.value = {
      imported: 0,
      updated: 0,
      skipped: 0,
      errors: [(e?.response?.data?.message) || e.message || '导入失败']
    }
  } finally {
    importing.value = false
  }
}

// 手动录入
const manualVisible = ref(false)
const manualForm = reactive({
  lab_ids: [],
  start_date: '',
  end_date: '',
  weekday: null,
  periods: [],
  course_name: '',
  teacher: ''
})

const openManual = () => {
  Object.assign(manualForm, {
    lab_ids: [],
    start_date: '',
    end_date: '',
    weekday: null,
    periods: [],
    course_name: '',
    teacher: ''
  })
  manualVisible.value = true
}

const handleManualSubmit = async () => {
  if (!manualForm.lab_ids.length) return ElMessage.warning('请至少选择一个课室')
  if (!manualForm.start_date || !manualForm.end_date) return ElMessage.warning('请选择生效日期范围')
  if (manualForm.end_date < manualForm.start_date) return ElMessage.warning('结束日期不能早于开始日期')
  if (!manualForm.weekday) return ElMessage.warning('请选择星期')
  if (!manualForm.periods.length) return ElMessage.warning('请至少选择一个节次')
  if (!manualForm.course_name.trim()) return ElMessage.warning('请填写课程名称')

  saving.value = true
  try {
    const res = await createCourseApi({
      lab_ids: manualForm.lab_ids,
      weekday: manualForm.weekday,
      periods: manualForm.periods,
      start_date: manualForm.start_date,
      end_date: manualForm.end_date,
      course_name: manualForm.course_name.trim(),
      teacher: manualForm.teacher.trim() || null
    })
    if (res.code === 200) {
      ElMessage.success(res.message || '录入成功')
      manualVisible.value = false
      handleSearch()
    }
  } finally {
    saving.value = false
  }
}

// 节次时间设置
const periodVisible = ref(false)
const periodSaving = ref(false)
const periodForm = ref([])

const openPeriodSettings = () => {
  periodForm.value = Object.keys(DEFAULT_PERIOD_TIMES).map((key) => {
    const period = Number(key)
    const time = periodTimes.value[period] || DEFAULT_PERIOD_TIMES[period]
    return { period, start_time: time[0], end_time: time[1] }
  })
  periodVisible.value = true
}

const handlePeriodSave = async () => {
  const items = periodForm.value
  for (const item of items) {
    if (!item.start_time || !item.end_time) {
      return ElMessage.warning(`请填写第${item.period}节的开始和结束时间`)
    }
    if (item.start_time >= item.end_time) {
      return ElMessage.warning(`第${item.period}节结束时间必须晚于开始时间`)
    }
  }
  for (let i = 0; i < items.length - 1; i += 1) {
    if (items[i].end_time > items[i + 1].start_time) {
      return ElMessage.warning(`第${items[i].period}节与第${items[i + 1].period}节时间重叠，请检查`)
    }
  }

  periodSaving.value = true
  try {
    const res = await updateCoursePeriodsApi(items)
    if (res.code === 200) {
      ElMessage.success('节次时间已保存，新课表与预约拦截立即按新时间计算')
      periodVisible.value = false
      await loadPeriods()
      await loadData()
    }
  } finally {
    periodSaving.value = false
  }
}

// 删除 / 清空
const handleDelete = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定删除「${row.lab_name || ''} ${WEEKDAY_TEXT[row.weekday] || ''} 第${row.period}节」的课程「${row.course_name}」吗？`,
      '删除课表',
      { type: 'warning' }
    )
  } catch {
    return
  }
  const res = await deleteCourseApi(row.id)
  if (res.code === 200) {
    ElMessage.success('删除成功')
    if (tableData.value.length === 1 && query.page > 1) query.page -= 1
    loadData()
  }
}

const handleClearAll = async () => {
  try {
    await ElMessageBox.confirm(
      '将删除全部课表占用（不影响已有预约）。此操作不可恢复，确定继续吗？',
      '清空全部课表占用',
      { type: 'warning', confirmButtonText: '确定清空' }
    )
  } catch {
    return
  }
  const res = await clearAllCourseApi()
  if (res.code === 200) {
    ElMessage.success(res.message || '已清空')
    query.page = 1
    loadData()
  }
}

onMounted(async () => {
  await loadLabs()
  await loadPeriods()
  loadData()
})
</script>

<style scoped>
.course-page {
  min-height: calc(100vh - 120px);
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
}

.title {
  font-size: 18px;
  font-weight: 600;
}

.card-tip {
  margin-left: 12px;
  color: #909399;
  font-size: 13px;
}

.header-actions {
  display: flex;
  gap: 8px;
  flex-wrap: wrap;
}

.filter-bar {
  display: flex;
  gap: 10px;
  flex-wrap: wrap;
  margin-bottom: 16px;
}

.lab-name {
  font-weight: 500;
}

.time-text {
  margin-left: 8px;
  color: #606266;
  font-size: 13px;
}

.pager {
  margin-top: 16px;
  justify-content: flex-end;
}

.table-empty {
  padding: 24px 0;
  color: #909399;
  font-size: 13px;
}

.tip-box {
  background: #f4f7ff;
  border: 1px solid #d9e4ff;
  border-radius: 8px;
  padding: 12px 14px;
  font-size: 13px;
  line-height: 1.8;
  color: #4b5563;
  margin-bottom: 14px;
}

.tip-title {
  font-weight: 600;
  color: #303133;
}

.example-box {
  background: #fafafa;
  border: 1px solid #ebeef5;
  border-radius: 8px;
  padding: 10px 14px;
  margin-bottom: 16px;
}

.example-title {
  font-size: 13px;
  color: #909399;
  margin-bottom: 6px;
}

.example-box pre {
  margin: 0;
  font-size: 12px;
  color: #606266;
  white-space: pre-wrap;
  word-break: break-all;
}

.result-box {
  margin-top: 16px;
  font-size: 13px;
  color: #303133;
}

.green {
  color: #67c23a;
}

.orange {
  color: #e6a23c;
}

.red {
  color: #f56c6c;
}

.error-list {
  margin: 8px 0 0;
  padding-left: 18px;
  color: #f56c6c;
  max-height: 160px;
  overflow: auto;
}

.manual-form {
  margin-top: 6px;
}

.range-sep {
  margin: 0 8px;
  color: #909399;
}

.period-time {
  color: #909399;
  font-size: 12px;
}

.period-setting-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 4px 4px 8px;
}

.period-setting-row {
  display: flex;
  align-items: center;
  gap: 6px;
}

.period-label {
  width: 56px;
  color: #303133;
  font-weight: 500;
}
</style>
