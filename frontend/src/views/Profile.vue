<template>
  <el-card class="profile-card">
    <template #header>
      <span>个人信息</span>
    </template>

    <el-form ref="formRef" :model="form" :rules="rules" label-width="80px" size="default">
      <!-- 头像上传 -->
      <el-form-item label="头像">
        <el-upload
          class="avatar-uploader"
          :action="uploadUrl"
          :show-file-list="false"
          :headers="uploadHeaders"
          name="file"
          :before-upload="beforeAvatarUpload"
          :on-success="handleAvatarSuccess"
          :on-error="handleAvatarError"
        >
          <img v-if="form.avatar" :src="form.avatar" class="avatar" alt="头像" />
          <div v-else class="avatar-placeholder">
            <el-icon><Plus /></el-icon>
          </div>
        </el-upload>
      </el-form-item>

      <el-form-item label="用户名">
        <el-input v-model="form.username" disabled />
      </el-form-item>
      <el-form-item label="角色">
        <el-input v-model="form.role" disabled />
      </el-form-item>
      <el-form-item label="姓名" prop="name">
        <el-input v-model="form.name" placeholder="请输入姓名" />
      </el-form-item>
      <el-form-item label="邮箱" prop="email">
        <el-input v-model="form.email" placeholder="请输入邮箱" />
      </el-form-item>
      <el-form-item label="手机号" prop="phone">
        <el-input v-model="form.phone" placeholder="请输入手机号" />
      </el-form-item>
      <el-form-item>
        <el-button type="primary" :loading="loading" @click="handleSave">保存</el-button>
        <el-button @click="resetForm">重置</el-button>
      </el-form-item>
    </el-form>
  </el-card>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import { getUserInfoApi, updateUserInfoApi } from '@/api/user'
import { getToken } from '@/utils/auth'

const formRef = ref(null)
const loading = ref(false)

// 上传地址（走 vite 代理）
const uploadUrl = '/api/files/upload'
// 上传时携带 token
const uploadHeaders = computed(() => ({ Authorization: `Bearer ${getToken()}` }))

const form = reactive({
  username: '',
  name: '',
  role: '',
  email: '',
  phone: '',
  avatar: ''
})

const rules = {
  name: [{ required: true, message: '请输入姓名', trigger: 'blur' }],
  email: [{ type: 'email', message: '邮箱格式错误', trigger: 'blur' }],
  phone: [{ pattern: /^1[3-9]\d{9}$/, message: '手机号格式错误', trigger: 'blur' }]
}

// 上传前校验：只能是图片，且不超过 5MB
const beforeAvatarUpload = (file) => {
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

// 上传成功回调
const handleAvatarSuccess = (res) => {
  if (res.code === 200) {
    form.avatar = res.data.url
    ElMessage.success('头像上传成功')
  } else {
    ElMessage.error(res.message || '上传失败')
  }
}

const handleAvatarError = () => {
  ElMessage.error('上传失败，请重试')
}

// 加载当前用户信息
const loadUserInfo = async () => {
  loading.value = true
  try {
    const res = await getUserInfoApi()
    if (res.code === 200) {
      Object.assign(form, res.data)
    }
  } finally {
    loading.value = false
  }
}

// 保存修改
const handleSave = () => {
  formRef.value.validate(async (valid) => {
    if (valid) {
      loading.value = true
      try {
        const res = await updateUserInfoApi({
          name: form.name,
          email: form.email,
          phone: form.phone,
          avatar: form.avatar
        })
        if (res.code === 200) {
          ElMessage.success('保存成功')
          Object.assign(form, res.data)
        }
      } finally {
        loading.value = false
      }
    }
  })
}

// 重置表单（重新加载）
const resetForm = () => {
  loadUserInfo()
}

onMounted(() => {
  loadUserInfo()
})
</script>

<style scoped>
.profile-card {
  max-width: 600px;
}

.avatar-uploader :deep(.el-upload) {
  border: 1px dashed #d9d9d9;
  border-radius: 6px;
  cursor: pointer;
  overflow: hidden;
  transition: border-color 0.3s;
}

.avatar-uploader :deep(.el-upload:hover) {
  border-color: #409eff;
}

.avatar,
.avatar-placeholder {
  width: 100px;
  height: 100px;
  display: block;
  object-fit: cover;
}

.avatar-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  color: #8c939d;
  font-size: 28px;
  background: #f5f7fa;
}
</style>
