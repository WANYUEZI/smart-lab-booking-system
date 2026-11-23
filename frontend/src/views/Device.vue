<template>
  <el-card>
    <template #header>
      <div class="card-header">
        <span>实验室设备管理</span>
      </div>
    </template>

    <!-- 搜索栏 -->
    <div class="search-bar">
      <el-input
        v-model="query.keywords"
        placeholder="请输入名称查询"
        clearable
        style="width: 200px"
        @keyup.enter="handleSearch"
        @clear="handleSearch"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
      <el-select
        v-model="query.lab_id"
        placeholder="请选择实验室"
        clearable
        style="width: 180px"
        @change="handleSearch"
      >
        <el-option v-for="lab in labOptions" :key="lab.id" :label="lab.name" :value="lab.id" />
      </el-select>
      <el-button type="primary" @click="handleSearch">查询</el-button>
      <el-button type="primary" plain @click="openAdd">新增</el-button>
    </div>

    <!-- 表格 -->
    <el-table :data="tableData" v-loading="loading" stripe border>
      <el-table-column prop="lab_name" label="所属实验室" width="130" show-overflow-tooltip />
      <el-table-column prop="name" label="设备名称" min-width="140" show-overflow-tooltip />
      <el-table-column label="图片" width="100">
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
      <el-table-column prop="spec" label="型号规格" width="140" show-overflow-tooltip />
      <el-table-column prop="quantity" label="数量" width="80" />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'danger'">
            {{ row.status === 1 ? '正常' : '维修' }}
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
      <el-form ref="formRef" :model="form" :rules="rules" label-width="110px">
        <el-form-item label="所属实验室" prop="lab_id">
          <el-select v-model="form.lab_id" placeholder="请选择实验室" style="width: 100%">
            <el-option v-for="lab in labOptions" :key="lab.id" :label="lab.name" :value="lab.id" />
          </el-select>
        </el-form-item>
        <el-form-item label="设备名称" prop="name">
          <el-input v-model="form.name" placeholder="请输入设备名称" />
        </el-form-item>
        <el-form-item label="图片">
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
            <img v-if="form.img" :src="form.img" class="img-preview" alt="设备图" />
            <el-icon v-else class="img-icon"><Plus /></el-icon>
          </el-upload>
        </el-form-item>
        <el-form-item label="型号规格" prop="spec">
          <el-input v-model="form.spec" placeholder="请输入型号规格" />
        </el-form-item>
        <el-form-item label="数量" prop="quantity">
          <el-input-number v-model="form.quantity" :min="1" :max="9999" />
        </el-form-item>
        <el-form-item label="状态">
          <el-radio-group v-model="form.status">
            <el-radio :value="1">正常</el-radio>
            <el-radio :value="0">维修</el-radio>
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
import { getEquipmentListApi, createEquipmentApi, updateEquipmentApi, deleteEquipmentApi } from '@/api/equipment'
import { getLabListApi } from '@/api/lab'
import { getToken } from '@/utils/auth'

const loading = ref(false)
const saving = ref(false)
const tableData = ref([])
const total = ref(0)
const labOptions = ref([])

const query = reactive({
  page: 1,
  page_size: 10,
  keywords: '',
  lab_id: null
})

// 上传
const uploadUrl = '/api/files/upload'
const uploadHeaders = computed(() => ({ Authorization: `Bearer ${getToken()}` }))

// 对话框
const dialogVisible = ref(false)
const isEdit = ref(false)
const dialogTitle = computed(() => (isEdit.value ? '编辑设备' : '新增设备'))
const formRef = ref(null)
const form = reactive({
  id: null,
  lab_id: null,
  name: '',
  img: '',
  spec: '',
  quantity: 1,
  status: 1
})

const rules = {
  lab_id: [{ required: true, message: '请选择所属实验室', trigger: 'change' }],
  name: [{ required: true, message: '请输入设备名称', trigger: 'blur' }]
}

// 加载实验室下拉
const loadLabs = async () => {
  try {
    const res = await getLabListApi({ page: 1, page_size: 100 })
    if (res.code === 200) {
      labOptions.value = res.data.list
    }
  } catch (e) {}
}

// 加载列表
const loadData = async () => {
  loading.value = true
  try {
    const res = await getEquipmentListApi(query)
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

// 图片上传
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
    ElMessage.success('图片上传成功')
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
    lab_id: row.lab_id,
    name: row.name,
    img: row.img,
    spec: row.spec,
    quantity: row.quantity,
    status: row.status
  })
  dialogVisible.value = true
}

// 重置表单
const resetForm = () => {
  formRef.value?.clearValidate()
  Object.assign(form, {
    id: null,
    lab_id: null,
    name: '',
    img: '',
    spec: '',
    quantity: 1,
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
        const res = await updateEquipmentApi(id, data)
        if (res.code === 200) ElMessage.success(res.message || '修改成功')
      } else {
        const res = await createEquipmentApi(form)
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
  ElMessageBox.confirm(`确定删除设备「${row.name}」吗？`, '提示', { type: 'warning' })
    .then(async () => {
      const res = await deleteEquipmentApi(row.id)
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
  loadLabs()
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
