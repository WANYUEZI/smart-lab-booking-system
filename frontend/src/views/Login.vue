<template>
  <div class="login-page">
    <div class="login-card">
      <!-- 左侧品牌区 -->
      <div class="login-banner">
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

      <!-- 右侧表单区 -->
      <div class="login-form">
        <h2>用户登录</h2>
        <el-form ref="loginFormRef" :model="loginForm" :rules="rules" size="large">
          <el-form-item prop="username">
            <el-input v-model="loginForm.username" placeholder="请输入用户名" :prefix-icon="User" />
          </el-form-item>
          <el-form-item prop="password">
            <el-input
              v-model="loginForm.password"
              type="password"
              placeholder="请输入密码"
              :prefix-icon="Lock"
              show-password
              @keyup.enter="handleLogin"
            />
          </el-form-item>
          <div class="form-extra">
            <el-checkbox v-model="loginForm.remember">记住密码</el-checkbox>
            <el-link type="primary" :underline="false">忘记密码？</el-link>
          </div>
          <el-form-item>
            <el-button type="primary" class="login-btn" @click="handleLogin">登 录</el-button>
          </el-form-item>
          <div v-if="registrationEnabled" class="form-footer">
            还没有账号？<el-link type="primary" :underline="false" @click="$router.push('/register')">立即注册</el-link>
          </div>
        </el-form>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { User, Lock } from '@element-plus/icons-vue'
import { ElMessage } from 'element-plus'
import { loginApi } from '@/api/auth'
import { getPublicSettingsApi } from '@/api/settings'
import { useUser } from '@/utils/user'

const router = useRouter()
const loginFormRef = ref(null)
const { saveLoginData } = useUser()

const registrationEnabled = ref(true)

onMounted(async () => {
  try {
    const res = await getPublicSettingsApi()
    if (res.code === 200) registrationEnabled.value = !!res.data.registration_enabled
  } catch (e) {
    // 读取失败时保持默认开放，不阻断登录
  }
})

const loginForm = reactive({
  username: '',
  password: '',
  remember: false
})

const rules = {
  username: [{ required: true, message: '请输入用户名', trigger: 'blur' }],
  password: [{ required: true, message: '请输入密码', trigger: 'blur' }]
}

const handleLogin = async () => {
  loginFormRef.value.validate(async (valid) => {
    if (valid) {
      const res = await loginApi(loginForm)
      saveLoginData(res.data)
      ElMessage.success('登录成功')
      router.push('/manager/home')
    }
  })
}
</script>

<style scoped>
.login-page {
  width: 100%;
  min-height: 100vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 24px;
  background:
    radial-gradient(circle at 15% 20%, rgba(34, 184, 207, 0.22), transparent 36%),
    radial-gradient(circle at 88% 78%, rgba(123, 147, 255, 0.35), transparent 42%),
    linear-gradient(135deg, #2f45c0 0%, #4a6cf7 55%, #7b93ff 100%);
}

.login-card {
  display: flex;
  width: 800px;
  height: 480px;
  background: #fff;
  border-radius: 18px;
  box-shadow: 0 28px 80px rgba(18, 34, 90, 0.32);
  overflow: hidden;
}

/* 左侧品牌区 */
.login-banner {
  width: 45%;
  background:
    radial-gradient(circle at 20% 86%, rgba(34, 184, 207, 0.35), transparent 40%),
    linear-gradient(160deg, #3a55d9 0%, #4a6cf7 55%, #6a8bff 100%);
  color: #fff;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 40px;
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

.login-banner h1 {
  font-size: 22px;
  font-weight: bold;
  margin-bottom: 8px;
  text-align: center;
}

.login-banner p {
  font-size: 13px;
  opacity: 0.8;
  letter-spacing: 1px;
}

/* 右侧表单区 */
.login-form {
  flex: 1;
  padding: 50px 45px;
  display: flex;
  flex-direction: column;
  justify-content: center;
}

.login-form h2 {
  font-size: 24px;
  color: #1f2a44;
  margin-bottom: 30px;
}

.form-extra {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
  margin-top: -10px;
}

.login-btn {
  width: 100%;
  height: 42px;
  margin-top: 10px;
  font-size: 15px;
}

.form-footer {
  text-align: center;
  font-size: 13px;
  color: #8a93a8;
}
</style>
