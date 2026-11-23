<template>
  <div class="register-page">
    <div class="register-card">
      <div class="register-banner">
        <svg
          class="banner-flask"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          stroke-width="1.5"
          stroke-linecap="round"
          stroke-linejoin="round"
        >
          <path d="M9 3h6" />
          <path d="M10 3v5.5L4.8 17.5A2 2 0 0 0 6.6 20.5h10.8a2 2 0 0 0 1.8-3L14 8.5V3" />
          <path d="M7 14h10" />
        </svg>
        <h1>智能实验室预约系统</h1>
        <p>Lab Reservation System</p>
      </div>

      <div class="register-form">
        <template v-if="registrationEnabled">
          <h2>用户注册</h2>
          <el-form ref="registerFormRef" :model="registerForm" :rules="rules" size="default">
          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item prop="username">
                <el-input v-model="registerForm.username" placeholder="用户名" :prefix-icon="User" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item prop="realName">
                <el-input v-model="registerForm.realName" placeholder="真实姓名" :prefix-icon="Postcard" />
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item prop="password">
                <el-input
                  v-model="registerForm.password"
                  type="password"
                  placeholder="密码"
                  :prefix-icon="Lock"
                  show-password
                />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item prop="confirmPassword">
                <el-input
                  v-model="registerForm.confirmPassword"
                  type="password"
                  placeholder="确认密码"
                  :prefix-icon="Lock"
                  show-password
                />
              </el-form-item>
            </el-col>
          </el-row>

          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item prop="studentNo">
                <el-input v-model="registerForm.studentNo" placeholder="学号/工号" :prefix-icon="Tickets" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item prop="role">
                <el-select v-model="registerForm.role" placeholder="选择身份" style="width: 100%">
                  <el-option label="学生" value="student" />
                  <el-option label="教师" value="teacher" />
                </el-select>
              </el-form-item>
            </el-col>
          </el-row>

          <el-form-item prop="department">
            <el-input v-model="registerForm.department" placeholder="所在院系" :prefix-icon="School" />
          </el-form-item>

          <el-row :gutter="16">
            <el-col :span="12">
              <el-form-item prop="phone">
                <el-input v-model="registerForm.phone" placeholder="手机号（用于预约联系）" :prefix-icon="Iphone" />
              </el-form-item>
            </el-col>
            <el-col :span="12">
              <el-form-item prop="email">
                <el-input v-model="registerForm.email" placeholder="邮箱（选填）" :prefix-icon="Message" />
              </el-form-item>
            </el-col>
          </el-row>

          <el-form-item>
            <el-button type="primary" class="register-btn" @click="handleRegister">注 册</el-button>
          </el-form-item>

          <div class="form-footer">
            已有账号？<el-link type="primary" :underline="false" @click="$router.push('/login')">返回登录</el-link>
          </div>
        </el-form>
        </template>
        <div v-else class="register-closed">
          <el-icon :size="42" color="#f56c6c"><CircleCloseFilled /></el-icon>
          <h3>自助注册已关闭</h3>
          <p>管理员已关闭自助注册，请联系管理员开通账号后再登录。</p>
          <el-button type="primary" @click="$router.push('/login')">返回登录</el-button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { User, Lock, Postcard, Tickets, School, Message, Iphone, CircleCloseFilled } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { registerApi } from '@/api/auth'
import { getPublicSettingsApi } from '@/api/settings'

const router = useRouter()
const registerFormRef = ref(null)
const registrationEnabled = ref(true)

onMounted(async () => {
  try {
    const res = await getPublicSettingsApi()
    if (res.code === 200) registrationEnabled.value = !!res.data.registration_enabled
  } catch (e) {
    // 读取失败时保持默认，后端注册接口还会再拦一次
  }
})

const registerForm = reactive({
  username: '',
  realName: '',
  password: '',
  confirmPassword: '',
  studentNo: '',
  role: '',
  department: '',
  phone: '',
  email: ''
})

const validateConfirmPassword = (rule, value, callback) => {
  if (value === '') {
    callback(new Error('请再次输入密码'))
  } else if (value !== registerForm.password) {
    callback(new Error('两次输入的密码不一致'))
  } else {
    callback()
  }
}

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  realName: [{ required: true, message: '请输入真实姓名', trigger: 'blur' }],
  password: [
    { required: true, message: '请输入密码', trigger: 'blur' },
    { min: 6, message: '密码长度不能少于6位', trigger: 'blur' }
  ],
  confirmPassword: [
    { required: true, validator: validateConfirmPassword, trigger: 'blur' }
  ],
  studentNo: [{ required: true, message: '请输入学号/工号', trigger: 'blur' }],
  role: [{ required: true, message: '请选择身份', trigger: 'change' }],
  department: [{ required: true, message: '请输入所在院系', trigger: 'blur' }],
  phone: [
    { required: true, message: '请输入手机号', trigger: 'blur' },
    { pattern: /^1[3-9]\d{9}$/, message: '请输入 11 位手机号', trigger: 'blur' }
  ]
}

const handleRegister = () => {
  registerFormRef.value.validate(async (valid) => {
    if (valid) {
      await registerApi({
        username: registerForm.username,
        password: registerForm.password,
        name: registerForm.realName,
        student_no: registerForm.studentNo,
        role: registerForm.role,
        department: registerForm.department,
        phone: registerForm.phone,
        email: registerForm.email || null,
      })
      ElMessage.success('注册成功，请登录')
      router.push('/login')
    }
  })
}
</script>

<style scoped>
.register-page {
  width: 100%;
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 30px 24px;
  background:
    radial-gradient(circle at 15% 20%, rgba(34, 184, 207, 0.22), transparent 36%),
    radial-gradient(circle at 88% 78%, rgba(123, 147, 255, 0.35), transparent 42%),
    linear-gradient(135deg, #2f45c0 0%, #4a6cf7 55%, #7b93ff 100%);
}

.register-card {
  display: flex;
  width: 850px;
  background: #fff;
  border-radius: 18px;
  box-shadow: 0 28px 80px rgba(18, 34, 90, 0.32);
  overflow: hidden;
}

/* 左侧品牌区 */
.register-banner {
  width: 38%;
  background:
    radial-gradient(circle at 20% 86%, rgba(34, 184, 207, 0.35), transparent 40%),
    linear-gradient(160deg, #3a55d9 0%, #4a6cf7 55%, #6a8bff 100%);
  color: #fff;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px 30px;
}

.banner-flask {
  width: 68px;
  height: 68px;
  margin-bottom: 22px;
  padding: 12px;
  border-radius: 18px;
  background: rgba(255, 255, 255, 0.14);
  box-shadow: inset 0 0 0 1px rgba(255, 255, 255, 0.22);
}

.register-banner h1 {
  font-size: 20px;
  font-weight: bold;
  margin-bottom: 8px;
  text-align: center;
}

.register-banner p {
  font-size: 13px;
  opacity: 0.8;
  letter-spacing: 1px;
}

/* 右侧表单区 */
.register-form {
  flex: 1;
  padding: 35px 40px;
}

.register-form h2 {
  font-size: 22px;
  color: #303133;
  margin-bottom: 20px;
}

.register-btn {
  width: 100%;
  margin-top: 5px;
}

.form-footer {
  text-align: center;
  font-size: 13px;
  color: #909399;
  margin-top: 5px;
}

.register-closed {
  text-align: center;
  padding: 60px 10px;
}

.register-closed h3 {
  margin: 16px 0 8px;
  font-size: 20px;
  color: #303133;
}

.register-closed p {
  color: #909399;
  font-size: 13px;
  line-height: 1.8;
  margin-bottom: 20px;
}
</style>
