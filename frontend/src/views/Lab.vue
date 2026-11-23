<template>
  <el-card>
    <template #header>
      <div class="card-header">
        <span>实验室管理</span>
      </div>
    </template>

    <!-- 搜索栏 -->
    <div class="search-bar">
      <el-input
        v-model="query.name"
        placeholder="请输入名称查询"
        clearable
        style="width: 240px"
        @keyup.enter="handleSearch"
        @clear="handleSearch"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
      <el-button type="primary" @click="handleSearch">查询</el-button>
      <el-button type="primary" plain @click="openAdd">新增</el-button>
    </div>

    <!-- 表格 -->
    <el-table :data="tableData" v-loading="loading" stripe border>
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="name" label="名称" width="120" />
      <el-table-column prop="description" label="简介" min-width="180" show-overflow-tooltip />
      <el-table-column label="封面" width="100">
        <template #default="{ row }">
          <el-image
            v-if="row.img"
            :src="row.img"
            style="width: 60px; height: 60px"
            fit="cover"
            :preview-src-list="[row.img]"
            preview-teleported
          />
          <span v-else>-</span>
        </template>
      </el-table-column>
      <el-table-column prop="location" label="位置" width="130" show-overflow-tooltip />
      <el-table-column prop="capacity" label="容量" width="80" />
      <el-table-column label="开放时间" width="140">
        <template #default="{ row }">
          {{ row.open_time && row.close_time ? `${row.open_time} - ${row.close_time}` : '-' }}
        </template>
      </el-table-column>
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'info'">
            {{ row.status === 1 ? '开启' : '关闭' }}
          </el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="150" fixed="right">
        <template #default="{ row }">
          <el-button link type="primary" @click="openEdit(row)">编辑</el-button>
          <el-button link type="danger" @click="handleDelete(row)">删除</el-button>
        </template>
      </el-table-column>
    </el-table>

    <!-- 分页 -->
    <div class="pagination">
      <el-pagination
        v-model:current-page="query.page"
        v-model:page-size="query.page_size"
        :total="total"
        :page-sizes="[10, 20, 50]"
        layout="total, sizes, prev, pager, next, jumper"
        background
        @size-change="loadData"
        @current-change="loadData"
      />
    </div>

    <!-- 新增/编辑对话框 -->
    <el-dialog
      v-model="dialogVisible"
      :title="dialogTitle"
      width="560px"
      @closed="resetForm"
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入实验室名称" />
        </el-form-item>
        <el-form-item label="简介" prop="description">
          <el-input v-model="form.description" type="textarea" :rows="2" placeholder="请输入简介" />
        </el-form-item>
        <el-form-item label="封面图">
          <el-upload
            class="img-uploader"
            :action="uploadUrl"
            :show-file-list="false"
            :headers="uploadHeaders"
            name="file"
            :before-upload="beforeImgUpload"
            :on-success="handleImgSuccess"
            :on-error="handleImgError"
          >
            <img v-if="form.img" :src="form.img" class="img-preview" alt="封面" />
            <el-icon v-else class="img-icon"><Plus /></el-icon>
          </el-upload>
        </el-form-item>
        <el-form-item label="位置" prop="location">
          <el-input v-model="form.location" placeholder="请输入位置" />
        </el-form-item>
        <el-form-item label="容量" prop="capacity">
          <el-input-number v-model="form.capacity" :min="0" :max="1000" />
        </el-form-item>
        <el-form-item label="开放时间">
          <div class="time-row">
            <el-time-select
              v-model="form.open_time"
              placeholder="开始时间"
              start="00:00"
              step="00:30"
              end="23:30"
              style="width: 120px"
            />
            <span class="time-sep">-</span>
            <el-time-select
              v-model="form.close_time"
              placeholder="结束时间"
              start="00:00"
              step="00:30"
              end="23:30"
              style="width: 120px"
            />
          </div>
        </el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="form.status">
            <el-radio :value="1">开启</el-radio>
            <el-radio :value="0">关闭</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { getLabListApi, createLabApi, updateLabApi, deleteLabApi } from '@/api/lab'
import { getToken } from '@/utils/auth'

const loading = ref(false)
const saving = ref(false)
const tableData = ref([])
const total = ref(0)

const query = reactive({
  page: 1,
  page_size: 10,
  name: ''
})

// 上传
const uploadUrl = '/api/files/upload'
const uploadHeaders = computed(() => ({ Authorization: `Bearer ${getToken()}` }))

// 对话框
const dialogVisible = ref(false)
const isEdit = ref(false)
const dialogTitle = computed(() => (isEdit.value ? '编辑实验室' : '新增实验室'))
const formRef = ref(null)
const form = reactive({
  id: null,
  name: '',
  description: '',
  location: '',
  capacity: 0,
  open_time: '',
  close_time: '',
  img: '',
  status: 1
})

const rules = {
  name: [{ required: true, message: '请输入实验室名称', trigger: 'blur' }]
}

// 加载列表
const loadData = async () => {
  loading.value = true
  try {
    const res = await getLabListApi(query)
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

// 封面图上传
const beforeImgUpload = (file) => {
  const isImage = file.type.startsWith('image/')
  if (!isImage) {
    ElMessage.error('只能上传图片文件')
    return false
  }
  const isLt5M = file.size / 1024 / 1024 < 5
  if (!isLt5M) {
    ElMessage.error('图片大小不能超过 5MB')
    return false
  }
  return true
}

const handleImgSuccess = (res) => {
  if (res.code === 200) {
    form.img = res.data.url
    ElMessage.success('封面上传成功')
  } else {
    ElMessage.error(res.message || '上传失败')
  }
}

const handleImgError = () => {
  ElMessage.error('上传失败，请重试')
}

// 打开新增
const openAdd = () => {
  isEdit.value = false
  resetForm()
  dialogVisible.value = true
}

// 打开编辑
const openEdit = (row) => {
  isEdit.value = true
  Object.assign(form, {
    id: row.id,
    name: row.name,
    description: row.description,
    location: row.location,
    capacity: row.capacity,
    open_time: row.open_time,
    close_time: row.close_time,
    img: row.img,
    status: row.status
  })
  dialogVisible.value = true
}

// 重置表单
const resetForm = () => {
  formRef.value?.clearValidate()
  Object.assign(form, {
    id: null,
    name: '',
    description: '',
    location: '',
    capacity: 0,
    open_time: '',
    close_time: '',
    img: '',
    status: 1
  })
}

// 提交
const handleSubmit = () => {
  formRef.value.validate(async (valid) => {
    if (!valid) return
    saving.value = true
    try {
      if (isEdit.value) {
        const { id, ...data } = form
        const res = await updateLabApi(id, data)
        if (res.code === 200) ElMessage.success(res.message || '修改成功')
      } else {
        const res = await createLabApi(form)
        if (res.code === 200) ElMessage.success(res.message || '新增成功')
      }
      dialogVisible.value = false
      loadData()
    } finally {
      saving.value = false
    }
  })
}

// 删除
const handleDelete = (row) => {
  ElMessageBox.confirm(`确定删除实验室「${row.name}」吗？`, '提示', { type: 'warning' })
    .then(async () => {
      const res = await deleteLabApi(row.id)
      if (res.code === 200) {
        ElMessage.success(res.message || '删除成功')
        if (tableData.value.length === 1 && query.page > 1) {
          query.page--
        }
        loadData()
      }
    })
    .catch(() => {})
}

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.card-header {
  font-weight: 600;
}

.search-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 16px;
}

.pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}

.time-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.time-sep {
  color: #909399;
}

.img-uploader :deep(.el-upload) {
  border: 1px dashed #d9d9d9;
  border-radius: 6px;
  cursor: pointer;
  overflow: hidden;
  transition: border-color 0.3s;
}

.img-uploader :deep(.el-upload:hover) {
  border-color: #409eff;
}

.img-preview {
  width: 100px;
  height: 100px;
  display: block;
  object-fit: cover;
}

.img-icon {
  width: 100px;
  height: 100px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #8c939d;
  font-size: 28px;
  background: #f5f7fa;
}
</style>
