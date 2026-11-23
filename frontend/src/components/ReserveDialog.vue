<template>
  <el-dialog
    :model-value="visible"
    title="预约"
    width="450px"
    :close-on-click-modal="false"
    @update:model-value="val => $emit('update:visible', val)"
    @close="resetForm"
  >
    <el-form
      ref="formRef"
      :model="form"
      :rules="rules"
      label-width="80px"
      style="padding-right: 30px; padding-top: 6px"
      v-loading="loading"
    >
      <el-form-item label="实验室">
        <el-input :model-value="labName" disabled />
      </el-form-item>
      <el-form-item label="设备">
        <el-input :model-value="equipmentName || '不指定设备（仅预约实验室）'" disabled />
      </el-form-item>
      <el-form-item label="预约日期" prop="date">
        <el-date-picker
          v-model="form.date"
          type="date"
          placeholder="请选择日期"
          value-format="YYYY-MM-DD"
          :disabled-date="disabledDate"
          style="width: 100%"
        />
      </el-form-item>
      <el-form-item label="开始时间" prop="start_time">
        <el-time-select
          v-model="form.start_time"
          placeholder="开始时间"
          :start="timeStart"
          step="00:30"
          :end="timeEnd"
          style="width: 100%"
        />
      </el-form-item>
      <el-form-item label="结束时间" prop="end_time">
        <el-time-select
          v-model="form.end_time"
          placeholder="结束时间"
          :start="timeStart"
          step="00:30"
          :end="timeEnd"
          style="width: 100%"
        />
      </el-form-item>
      <el-form-item label="备注">
        <el-input v-model="form.remark" type="textarea" :rows="2" placeholder="请输入备注信息" />
      </el-form-item>
    </el-form>
    <template #footer>
      <el-button @click="$emit('update:visible', false)">取消</el-button>
      <el-button type="primary" :loading="loading" @click="handleSubmit">确定</el-button>
    </template>
  </el-dialog>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { createReservationApi } from '@/api/reservation'
import { getHolidayListApi } from '@/api/holiday'

const props = defineProps({
  visible: { type: Boolean, default: false },
  labId: { type: Number, default: null },
  labName: { type: String, default: '' },
  equipmentId: { type: Number, default: null },
  equipmentName: { type: String, default: '' },
  openTime: { type: String, default: '' },
  closeTime: { type: String, default: '' }
})

const emit = defineEmits(['update:visible', 'success'])

const loading = ref(false)
const formRef = ref(null)
const form = reactive({
  date: '',
  start_time: '',
  end_time: '',
  remark: ''
})

// 时间可选范围：按实验室开放时间限制，没配则全天
const timeStart = computed(() => props.openTime || '00:00')
const timeEnd = computed(() => props.closeTime || '23:30')

const rules = {
  date: [{ required: true, message: '请选择预约日期', trigger: 'change' }],
  start_time: [{ required: true, message: '请选择开始时间', trigger: 'change' }],
  end_time: [{ required: true, message: '请选择结束时间', trigger: 'change' }]
}

// 禁止选择今天之前，以及放假期间（含起止日）
const holidays = ref([])
const fmtDate = (date) => {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, '0')}-${String(date.getDate()).padStart(2, '0')}`
}
const disabledDate = (date) => {
  const today = new Date()
  today.setHours(0, 0, 0, 0)
  if (date.getTime() < today.getTime()) return true
  const str = fmtDate(date)
  return holidays.value.some((h) => str >= h.start_date && str <= h.end_date)
}

// 打开对话框时拉取假期，用于禁选日期
const loadHolidays = async () => {
  try {
    const res = await getHolidayListApi({ page: 1, page_size: 100 })
    if (res.code === 200) holidays.value = res.data.list || []
  } catch (e) {
    holidays.value = []
  }
}

// 对话框打开时重置表单
watch(
  () => props.visible,
  (val) => {
    if (val) {
      resetForm()
      loadHolidays()
    }
  }
)

const resetForm = () => {
  formRef.value?.clearValidate()
  form.date = ''
  form.start_time = ''
  form.end_time = ''
  form.remark = ''
}

const handleSubmit = () => {
  formRef.value.validate(async (valid) => {
    if (!valid) return
    if (form.start_time >= form.end_time) {
      ElMessage.error('结束时间必须晚于开始时间')
      return
    }
    // 不能预约已过期的时间段：选今天时，结束时间不能早于当前时间
    const today = new Date()
    const todayStr = `${today.getFullYear()}-${String(today.getMonth() + 1).padStart(2, '0')}-${String(today.getDate()).padStart(2, '0')}`
    if (form.date === todayStr) {
      const nowTime = `${String(today.getHours()).padStart(2, '0')}:${String(today.getMinutes()).padStart(2, '0')}`
      if (form.end_time <= nowTime) {
        ElMessage.error('不能预约已过期的时间段')
        return
      }
    }
    // 放假期间不可预约（后端也会拦，这里提前提示）
    const holiday = holidays.value.find(
      (h) => form.date >= h.start_date && form.date <= h.end_date
    )
    if (holiday) {
      ElMessage.error(`${form.date} 在「${holiday.name}」放假期间，不能预约`)
      return
    }
    // 校验时间在实验室开放时间内
    if (props.openTime && form.start_time < props.openTime) {
      ElMessage.error(`开始时间不能早于开放时间 ${props.openTime}`)
      return
    }
    if (props.closeTime && form.end_time > props.closeTime) {
      ElMessage.error(`结束时间不能晚于关闭时间 ${props.closeTime}`)
      return
    }
    loading.value = true
    try {
      const data = {
        lab_id: props.labId,
        equipment_id: props.equipmentId || null,
        date: form.date,
        start_time: form.start_time,
        end_time: form.end_time,
        remark: form.remark || null
      }
      const res = await createReservationApi(data)
      if (res.code === 200) {
        ElMessage.success(res.message || '预约提交成功')
        emit('update:visible', false)
        emit('success')
      }
    } finally {
      loading.value = false
    }
  })
}
</script>
