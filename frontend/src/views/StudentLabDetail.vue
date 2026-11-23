<template>
  <div class="detail-page">
    <div v-loading="loading">
      <template v-if="lab">
        <!-- 顶部标题栏 -->
        <div class="detail-header">
          <div>
            <div class="lab-title">{{ lab.name }}设备列表</div>
            <div class="lab-sub">
              简介：{{ lab.description || '-' }}
            </div>
          </div>
          <div class="header-actions">
            <el-button type="primary" @click="openReserveLab">预约实验室</el-button>
            <el-button @click="goBack">返回实验室列表</el-button>
          </div>
        </div>

        <!-- 实验室信息条 -->
        <div class="lab-bar">
          <span>位置：{{ lab.location || '-' }}</span>
          <el-divider direction="vertical" />
          <span>容纳 {{ lab.capacity }}人</span>
          <el-divider direction="vertical" />
          <span>开放：{{ lab.open_time && lab.close_time ? `${lab.open_time} - ${lab.close_time}` : '-' }}</span>
        </div>

        <!-- 设备表格 -->
        <el-card>
          <el-table :data="equipments" stripe border>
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
            <el-table-column prop="name" label="设备名称" min-width="160" show-overflow-tooltip />
            <el-table-column prop="spec" label="型号规格" width="160" show-overflow-tooltip />
            <el-table-column prop="quantity" label="数量" width="90" />
            <el-table-column label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="row.status === 1 ? 'success' : 'danger'">
                  {{ row.status === 1 ? '正常' : '维修' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="100" fixed="right">
              <template #default="{ row }">
                <el-button link type="primary" @click="openReserveEquipment(row)">预约</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-card>

        <!-- 预约对话框 -->
        <ReserveDialog
          v-model:visible="reserveVisible"
          :lab-id="lab.id"
          :lab-name="lab.name"
          :equipment-id="reserveEquipmentId"
          :equipment-name="reserveEquipmentName"
          :open-time="lab.open_time"
          :close-time="lab.close_time"
          @success="loadData"
        />
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { getStudentLabDetailApi } from '@/api/lab'
import ReserveDialog from '@/components/ReserveDialog.vue'

const route = useRoute()
const router = useRouter()
const loading = ref(false)
const lab = ref(null)
const equipments = ref([])

// 预约
const reserveVisible = ref(false)
const reserveEquipment = ref(null)
const reserveEquipmentId = computed(() => reserveEquipment.value?.id ?? null)
const reserveEquipmentName = computed(() => reserveEquipment.value?.name ?? '')
const openReserveLab = () => {
  reserveEquipment.value = null
  reserveVisible.value = true
}
const openReserveEquipment = (row) => {
  reserveEquipment.value = row
  reserveVisible.value = true
}

const loadData = async () => {
  loading.value = true
  try {
    const res = await getStudentLabDetailApi(route.params.id)
    if (res.code === 200) {
      lab.value = res.data.lab
      equipments.value = res.data.equipments
    }
  } finally {
    loading.value = false
  }
}

const goBack = () => {
  router.push('/manager/labs')
}

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.detail-page {
  padding: 4px;
}

.detail-header {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  margin-bottom: 16px;
}

.lab-title {
  font-size: 20px;
  font-weight: 600;
  color: #303133;
}

.lab-sub {
  margin-top: 6px;
  color: #606266;
  font-size: 14px;
}

.lab-bar {
  display: flex;
  align-items: center;
  background: #fff;
  border: 1px solid #e4e7ed;
  border-radius: 6px;
  padding: 12px 16px;
  margin-bottom: 16px;
  color: #606266;
  font-size: 14px;
}
</style>
