<template>
  <el-card class="holiday-page">
    <template #header>
      <div class="card-header">
        <span>假期设置</span>
        <el-button type="primary" @click="openCreate">新增假期</el-button>
      </div>
    </template>

    <div class="tip">
      放假期间（含起止日）所有实验室均不可预约。可添加多段假期（如寒假、暑假、国庆等），每段一条记录。
    </div>

    <el-table v-loading="loading" :data="tableData" border empty-text="还没有设置假期">
      <el-table-column prop="name" label="假期名称" min-width="180">
        <template #default="{ row }">
          <div class="name-cell">
            <span class="name-text">{{ row.name }}</span>
            <el-tag v-if="rangeState(row) === '进行中'" type="warning" size="small">进行中</el-tag>
            <el-tag v-else-if="rangeState(row) === '未开始'" type="info" size="small">未开始</el-tag>
            <el-tag v-else type="info" size="small" effect="plain">已结束</el-tag>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="start_date" label="开始日期" width="180" />
      <el-table-column prop="end_date" label="结束日期" width="180" />
      <el-table-column label="时长" width="100">
        <template #default="{ row }">{{ daysOf(row) }} 天</template>
      </el-table-column>
      <el-table-column label="操作" width="150" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <div class="pagination">
      <el-pagination
        v-model:current-page="query.page"
        v-model:page-size="query.page_size"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next"
        background
        @size-change="loadData"
        @current-change="loadData"
      />
    </div>

    <!-- 新增/编辑弹窗 -->
    <el-dialog v-model="dialogVisible" :title="form.id ? '编辑假期' : '新增假期'" width="480px">
      <el-form ref="formRef" :model="form" :rules="rules" label-width="90px">
        <el-form-item label="假期名称" prop="name">
          <el-input v-model="form.name" placeholder="如 国庆、寒假" maxlength="20" show-word-limit />
        </el-form-item>
        <el-form-item label="放假日期" prop="range">
          <el-date-picker
            v-model="form.range"
            type="daterange"
            range-separator="至"
            start-placeholder="开始日期"
            end-placeholder="结束日期"
            value-format="YYYY-MM-DD"
            style="width: 100%"
          />
        </el-form-item>
      </el-form>
      <div class="dialog-tip">该区间内所有实验室都将被标记为不可预约，请确认日期无误。</div>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getHolidayListApi,
  createHolidayApi,
  updateHolidayApi,
  deleteHolidayApi
} from '@/api/holiday'

const loading = ref(false)
const saving = ref(false)
const tableData = ref([])
const total = ref(0)

const query = reactive({ page: 1, page_size: 10 })

const dialogVisible = ref(false)
const formRef = ref(null)
const form = reactive({ id: null, name: '', range: [] })

const rules = {
  name: [{ required: true, message: '请输入假期名称', trigger: 'blur' }],
  range: [{ required: true, message: '请选择放假日期范围', trigger: 'change' }]
}

const todayStr = () => {
  const d = new Date()
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

const rangeState = (row) => {
  const today = todayStr()
  if (row.end_date < today) return '已结束'
  if (row.start_date > today) return '未开始'
  return '进行中'
}

const daysOf = (row) => {
  if (!row.start_date || !row.end_date) return 0
  const start = new Date(row.start_date)
  const end = new Date(row.end_date)
  return Math.round((end - start) / 86400000) + 1
}

const loadData = async () => {
  loading.value = true
  try {
    const res = await getHolidayListApi(query)
    if (res.code === 200) {
      tableData.value = res.data.list
      total.value = res.data.total
    }
  } finally {
    loading.value = false
  }
}

const openCreate = () => {
  form.id = null
  form.name = ''
  form.range = []
  dialogVisible.value = true
  formRef.value?.clearValidate()
}

const openEdit = (row) => {
  form.id = row.id
  form.name = row.name
  form.range = [row.start_date, row.end_date]
  dialogVisible.value = true
  formRef.value?.clearValidate()
}

const handleSubmit = () => {
  formRef.value.validate(async (valid) => {
    if (!valid) return
    saving.value = true
    try {
      const data = {
        name: form.name.trim(),
        start_date: form.range[0],
        end_date: form.range[1]
      }
      const res = form.id
        ? await updateHolidayApi(form.id, data)
        : await createHolidayApi(data)
      if (res.code === 200) {
        ElMessage.success(res.message || '保存成功')
        dialogVisible.value = false
        loadData()
      }
    } finally {
      saving.value = false
    }
  })
}

const handleDelete = (row) => {
  ElMessageBox.confirm(`确定删除假期「${row.name}」吗？删除后该区间恢复可预约。`, '提示', {
    type: 'warning'
  })
    .then(async () => {
      const res = await deleteHolidayApi(row.id)
      if (res.code === 200) {
        ElMessage.success('删除成功')
        loadData()
      }
    })
    .catch(() => {})
}

onMounted(loadData)
</script>

<style scoped>
.holiday-page {
  height: 100%;
}

.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-weight: 600;
}

.tip {
  padding: 10px 12px;
  margin-bottom: 16px;
  border-radius: 6px;
  background: #f4f8ff;
  border-left: 3px solid #409eff;
  color: #606266;
  font-size: 13px;
  line-height: 1.6;
}

.name-cell {
  display: flex;
  align-items: center;
  gap: 8px;
}

.name-text {
  color: #303133;
  font-size: 14px;
}

.pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.dialog-tip {
  margin-top: -6px;
  padding-left: 90px;
  font-size: 12px;
  color: #909399;
}
</style>
