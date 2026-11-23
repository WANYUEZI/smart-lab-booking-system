<template>
  <el-card>
    <template #header>
      <div class="card-header">
        <span>用户列表</span>
        <el-button type="primary" @click="openAdd">新增用户</el-button>
      </div>
    </template>

    <!-- 系统开关 -->
    <div class="setting-row">
      <div class="setting-card">
        <div class="setting-title">自助注册</div>
        <div class="setting-status">
          当前：<b :class="registrationEnabled ? 'open' : 'closed'">{{ registrationEnabled ? '开放' : '关闭' }}</b>
        </div>
        <div class="setting-desc">
          关闭后登录页与注册页不再显示注册入口，用户无法提交注册表单；已有账号不受影响。
        </div>
        <el-button
          :type="registrationEnabled ? 'danger' : 'primary'"
          plain
          :loading="settingSaving"
          @click="handleToggleRegistration"
        >
          {{ registrationEnabled ? '关闭自助注册' : '开启自助注册' }}
        </el-button>
      </div>
      <div class="setting-card">
        <div class="setting-title">批量导入导出账号</div>
        <div class="setting-desc">
          Excel/CSV 表头包含关键字：工号、姓名、联系方式、初始密码、角色（管理员/教师/学生）。
          重复工号会跳过并提示，不覆盖已有账号。
        </div>
        <div class="setting-actions">
          <el-button @click="openImport">批量导入</el-button>
          <el-button :loading="exporting" @click="handleExport">导出账号</el-button>
        </div>
      </div>
    </div>

    <!-- 搜索栏 -->
    <div class="search-bar">
      <el-input
        v-model="query.keyword"
        placeholder="按用户名/姓名搜索"
        clearable
        style="width: 240px"
        @keyup.enter="handleSearch"
        @clear="handleSearch"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
      <el-button type="primary" @click="handleSearch">搜索</el-button>
      <el-button @click="handleReset">重置</el-button>
    </div>

    <!-- 表格 -->
    <el-table :data="tableData" v-loading="loading" stripe border>
      <el-table-column prop="id" label="ID" width="70" />
      <el-table-column prop="username" label="用户名" width="120" />
      <el-table-column prop="name" label="姓名" width="120" />
      <el-table-column label="角色" width="100">
        <template #default="{ row }">
          <el-tag :type="roleTagType(row.role)">{{ roleText(row.role) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="email" label="邮箱" min-width="160" show-overflow-tooltip />
      <el-table-column prop="phone" label="手机号" width="130" />
      <el-table-column label="状态" width="90">
        <template #default="{ row }">
          <el-tag :type="row.status === 1 ? 'success' : 'info'">
            {{ row.status === 1 ? '正常' : '禁用' }}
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
      width="480px"
      @closed="resetForm"
    >
      <el-form ref="formRef" :model="form" :rules="rules" label-width="80px">
        <el-form-item label="用户名" prop="username">
          <el-input v-model="form.username" :disabled="isEdit" placeholder="请输入用户名" />
        </el-form-item>
        <el-form-item v-if="!isEdit" label="密码" prop="password">
          <el-input v-model="form.password" type="password" show-password placeholder="请输入密码" />
        </el-form-item>
        <el-form-item label="姓名" prop="name">
          <el-input v-model="form.name" placeholder="请输入姓名" />
        </el-form-item>
        <el-form-item label="角色" prop="role">
          <el-select v-model="form.role" style="width: 100%">
            <el-option label="学生" value="student" />
            <el-option label="教师" value="teacher" />
            <el-option label="管理员" value="admin" />
          </el-select>
        </el-form-item>
        <el-form-item label="邮箱" prop="email">
          <el-input v-model="form.email" placeholder="请输入邮箱" />
        </el-form-item>
        <el-form-item label="手机号" prop="phone">
          <el-input v-model="form.phone" placeholder="请输入手机号" />
        </el-form-item>
        <el-form-item v-if="isEdit" label="状态" prop="status">
          <el-radio-group v-model="form.status">
            <el-radio :value="1">正常</el-radio>
            <el-radio :value="0">禁用</el-radio>
          </el-radio-group>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" :loading="saving" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>

    <!-- 批量导入 -->
    <el-dialog v-model="importVisible" title="批量导入账号（Excel / CSV）" width="640px">
      <div class="import-tip">
        <div>表头包含关键字即可：工号/学号、姓名、联系方式、初始密码、角色。</div>
        <div>角色可填「管理员」「教师」「学生」，也认 老师/teacher；本科生、研究生按学生处理；留空默认学生。</div>
        <div>行内密码留空时使用下面的默认初始密码；重复或已存在的工号会跳过并提示。</div>
      </div>
      <div class="example-box">
        <div class="example-title">示例 CSV</div>
        <pre>工号,姓名,联系方式,初始密码,角色
20210010001,张三,13800138000,InitPass01,学生
20210010002,李四,lisi@school.edu.cn,InitPass02,学生
T001,王老师,wang@school.edu.cn,InitPass03,教师</pre>
      </div>

      <el-form label-width="100px">
        <el-form-item label="文件">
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
              <div class="el-upload__tip">支持 .csv、.xlsx、.xlsm</div>
            </template>
          </el-upload>
        </el-form-item>
        <el-form-item label="默认初始密码">
          <el-input v-model="defaultPassword" placeholder="行内未填密码时使用，至少 6 位" maxlength="30" />
        </el-form-item>
      </el-form>

      <div v-if="importResult" class="import-result">
        <div>
          成功导入 <b class="green">{{ importResult.imported }}</b> 个，跳过
          <b class="red">{{ importResult.skipped }}</b> 行
        </div>
        <ul v-if="importResult.errors?.length" class="error-list">
          <li v-for="(err, index) in importResult.errors" :key="index">{{ err }}</li>
        </ul>
      </div>

      <template #footer>
        <el-button @click="importVisible = false">关闭</el-button>
        <el-button type="primary" :loading="importing" @click="handleImport">开始导入</el-button>
      </template>
    </el-dialog>
  </el-card>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  getUserListApi,
  createUserApi,
  updateUserApi,
  deleteUserApi,
  importUsersApi,
  exportUsersCsv
} from '@/api/user'
import { getPublicSettingsApi, updateRegistrationSettingApi } from '@/api/settings'

const loading = ref(false)
const saving = ref(false)
const tableData = ref([])
const total = ref(0)

const query = reactive({
  page: 1,
  page_size: 10,
  keyword: ''
})

const roleText = (role) => ({ admin: '管理员', teacher: '教师', student: '学生' })[role] || '学生'
const roleTagType = (role) => ({ admin: 'danger', teacher: 'warning', student: 'primary' })[role] || 'primary'

// 对话框
const dialogVisible = ref(false)
const isEdit = ref(false)
const dialogTitle = computed(() => (isEdit.value ? '编辑用户' : '新增用户'))
const formRef = ref(null)
const form = reactive({
  id: null,
  username: '',
  password: '',
  name: '',
  role: 'student',
  email: '',
  phone: '',
  status: 1
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }],
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  role: [{ required: true, message: '请选择角色', trigger: 'change' }],
  email: [{ type: 'email', message: '邮箱格式错误', trigger: 'blur' }],
  phone: [{ pattern: /^1[3-9]\d{9}$/, message: '手机号格式错误', trigger: 'blur' }]
}

// 加载用户列表
const loadData = async () => {
  loading.value = true
  try {
    const res = await getUserListApi(query)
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
  query.keyword = ''
  query.page = 1
  loadData()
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
    username: row.username,
    name: row.name,
    role: row.role,
    email: row.email,
    phone: row.phone,
    status: row.status
  })
  dialogVisible.value = true
}

// 重置表单
const resetForm = () => {
  formRef.value?.clearValidate()
  Object.assign(form, {
    id: null,
    username: '',
    password: '',
    name: '',
    role: 'student',
    email: '',
    phone: '',
    status: 1
  })
}

// 提交（新增/编辑）
const handleSubmit = () => {
  formRef.value.validate(async (valid) => {
    if (!valid) return
    saving.value = true
    try {
      if (isEdit.value) {
        const { username, password, id, ...data } = form
        const res = await updateUserApi(id, data)
        if (res.code === 200) ElMessage.success(res.message || '修改成功')
      } else {
        const res = await createUserApi(form)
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
  ElMessageBox.confirm(`确定删除用户「${row.username}」吗？`, '提示', {
    type: 'warning'
  })
    .then(async () => {
      const res = await deleteUserApi(row.id)
      if (res.code === 200) {
        ElMessage.success(res.message || '删除成功')
        // 删到当前页没数据时回退一页
        if (tableData.value.length === 1 && query.page > 1) {
          query.page--
        }
        loadData()
      }
    })
    .catch(() => {})
}

// 自助注册开关
const registrationEnabled = ref(true)
const settingSaving = ref(false)

const loadSettings = async () => {
  try {
    const res = await getPublicSettingsApi()
    if (res.code === 200) registrationEnabled.value = !!res.data.registration_enabled
  } catch (e) {
    // 忽略，保持默认开放
  }
}

const handleToggleRegistration = async () => {
  const target = !registrationEnabled.value
  if (!target) {
    try {
      await ElMessageBox.confirm(
        '关闭后登录页与注册页将不再显示注册入口，用户无法自行注册。确定关闭吗？',
        '关闭自助注册',
        { type: 'warning' }
      )
    } catch {
      return
    }
  }
  settingSaving.value = true
  try {
    const res = await updateRegistrationSettingApi(target)
    if (res.code === 200) {
      registrationEnabled.value = !!res.data.registration_enabled
      ElMessage.success(res.message || '设置成功')
    }
  } finally {
    settingSaving.value = false
  }
}

// 批量导入
const importVisible = ref(false)
const importFile = ref(null)
const importResult = ref(null)
const importing = ref(false)
const defaultPassword = ref('')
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
  if (!importFile.value) return ElMessage.warning('请先选择文件')
  if (defaultPassword.value && defaultPassword.value.length < 6) {
    return ElMessage.warning('默认初始密码至少 6 位')
  }
  importing.value = true
  try {
    const formData = new FormData()
    formData.append('file', importFile.value)
    formData.append('default_password', defaultPassword.value || '')
    const res = await importUsersApi(formData)
    if (res.code === 200) {
      importResult.value = res.data
      const hasSkip = res.data.skipped > 0
      ElMessage[hasSkip ? 'warning' : 'success'](
        `导入完成：成功 ${res.data.imported} 个，跳过 ${res.data.skipped} 行`
      )
      query.page = 1
      loadData()
    }
  } catch (e) {
    importResult.value = {
      imported: 0,
      skipped: 0,
      errors: [e?.response?.data?.message || e.message || '导入失败']
    }
  } finally {
    importing.value = false
  }
}

// 导出
const exporting = ref(false)
const handleExport = async () => {
  exporting.value = true
  try {
    await exportUsersCsv()
    ElMessage.success('账号已导出（不含密码）')
  } catch (e) {
    ElMessage.error(e.message || '导出失败')
  } finally {
    exporting.value = false
  }
}

onMounted(() => {
  loadSettings()
  loadData()
})
</script>

<style scoped>
.card-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.setting-row {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px;
  margin-bottom: 18px;
}

.setting-card {
  border: 1px solid #ebeef5;
  border-radius: 10px;
  padding: 16px 18px;
  background: #fafcff;
}

.setting-title {
  font-size: 16px;
  font-weight: 600;
  color: #303133;
}

.setting-status {
  margin: 8px 0 6px;
  font-size: 14px;
}

.setting-status .open {
  color: #67c23a;
}

.setting-status .closed {
  color: #f56c6c;
}

.setting-desc {
  color: #909399;
  font-size: 13px;
  line-height: 1.7;
  margin-bottom: 12px;
}

.setting-actions {
  display: flex;
  gap: 8px;
}

.import-tip {
  background: #f4f7ff;
  border: 1px solid #d9e4ff;
  border-radius: 8px;
  padding: 12px 14px;
  font-size: 13px;
  line-height: 1.8;
  color: #4b5563;
  margin-bottom: 14px;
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

.import-result {
  font-size: 13px;
}

.green {
  color: #67c23a;
}

.red {
  color: #f56c6c;
}

.error-list {
  margin: 8px 0 0;
  padding-left: 18px;
  max-height: 160px;
  overflow: auto;
  color: #f56c6c;
}

@media (max-width: 900px) {
  .setting-row {
    grid-template-columns: 1fr;
  }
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
</style>
