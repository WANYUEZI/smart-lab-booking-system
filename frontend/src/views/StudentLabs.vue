<template>
  <div class="labs-page">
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
    </div>

    <!-- 卡片列表 -->
    <div v-loading="loading" class="card-grid">
      <el-empty v-if="!loading && tableData.length === 0" description="暂无实验室" />
      <el-card v-for="lab in tableData" :key="lab.id" class="lab-card" shadow="hover">
        <!-- 封面 -->
        <div class="lab-cover">
          <el-image
            v-if="lab.img"
            :src="lab.img"
            fit="cover"
            :preview-src-list="[lab.img]"
            preview-teleported
          />
          <div v-else class="cover-placeholder">
            <el-icon :size="40"><OfficeBuilding /></el-icon>
          </div>
          <el-tag
            class="status-tag"
            :type="lab.status === 1 ? 'success' : 'info'"
          >
            {{ lab.status === 1 ? '开放' : '关闭' }}
          </el-tag>
        </div>

        <div class="lab-info">
          <div class="lab-name">{{ lab.name }}</div>
          <div class="lab-meta">
            <div>位置: {{ lab.location || '-' }}</div>
            <div>容量: {{ lab.capacity }}人</div>
            <div>开放: {{ lab.open_time && lab.close_time ? `${lab.open_time} - ${lab.close_time}` : '-' }}</div>
          </div>
          <div class="lab-actions">
            <el-button type="primary" plain @click="goDetail(lab)">查看设备</el-button>
            <el-button type="primary" @click="openReserve(lab)">预约</el-button>
          </div>
        </div>
      </el-card>
    </div>

    <!-- 预约对话框 -->
    <ReserveDialog
      v-model:visible="reserveVisible"
      :lab-id="reserveLabId"
      :lab-name="reserveLabName"
      :equipment-id="null"
      :equipment-name="''"
      :open-time="reserveLabOpenTime"
      :close-time="reserveLabCloseTime"
      @success="loadData"
    />

    <!-- 分页 -->
    <div class="pagination">
      <el-pagination
        v-model:current-page="query.page"
        v-model:page-size="query.page_size"
        :total="total"
        :page-sizes="[8, 12, 20]"
        layout="total, sizes, prev, pager, next"
        background
        @size-change="loadData"
        @current-change="loadData"
      />
    </div>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { getStudentLabListApi } from '@/api/lab'
import ReserveDialog from '@/components/ReserveDialog.vue'

const router = useRouter()
const loading = ref(false)
const tableData = ref([])
const total = ref(0)

// 预约
const reserveVisible = ref(false)
const reserveLab = ref(null)
const reserveLabId = computed(() => reserveLab.value?.id ?? null)
const reserveLabName = computed(() => reserveLab.value?.name ?? '')
const reserveLabOpenTime = computed(() => reserveLab.value?.open_time ?? '')
const reserveLabCloseTime = computed(() => reserveLab.value?.close_time ?? '')
const openReserve = (lab) => {
  reserveLab.value = lab
  reserveVisible.value = true
}

const query = reactive({
  page: 1,
  page_size: 8,
  name: ''
})

const loadData = async () => {
  loading.value = true
  try {
    const res = await getStudentLabListApi(query)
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

const goDetail = (lab) => {
  router.push(`/manager/lab/${lab.id}`)
}

onMounted(() => {
  loadData()
})
</script>

<style scoped>
.labs-page {
  padding: 4px;
}

.search-bar {
  display: flex;
  gap: 12px;
  margin-bottom: 20px;
}

.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  gap: 20px;
}

.lab-card {
  border-radius: 14px;
  overflow: hidden;
  transition: transform 0.22s ease, box-shadow 0.22s ease;
}

.lab-card:hover {
  transform: translateY(-4px);
  box-shadow: 0 16px 36px rgba(38, 60, 120, 0.14);
}

.lab-card :deep(.el-card__body) {
  padding: 0;
}

.lab-cover {
  position: relative;
  height: 160px;
  background: #eef2fa;
  overflow: hidden;
}

.lab-cover .el-image,
.cover-placeholder {
  width: 100%;
  height: 100%;
}

.lab-cover .el-image {
  transition: transform 0.35s ease;
}

.lab-card:hover .lab-cover .el-image {
  transform: scale(1.04);
}

.cover-placeholder {
  display: flex;
  align-items: center;
  justify-content: center;
  color: #b6c0d8;
  background: linear-gradient(135deg, #eff3fb, #e2e9f7);
}

.status-tag {
  position: absolute;
  top: 12px;
  right: 12px;
  z-index: 2;
}

.lab-info {
  padding: 16px 18px 18px;
}

.lab-name {
  font-size: 16px;
  font-weight: 600;
  margin-bottom: 8px;
  color: #1f2a44;
}

.lab-meta {
  font-size: 13px;
  color: #6b7690;
  line-height: 1.8;
  margin-bottom: 16px;
}

.lab-actions {
  display: flex;
  gap: 10px;
}

.lab-actions .el-button {
  flex: 1;
}

.pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 20px;
}
</style>
