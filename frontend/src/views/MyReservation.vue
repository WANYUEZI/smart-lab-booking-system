<template>
  <el-card>
    <template #header>
      <div class="card-header">我的预约记录</div>
    </template>

    <!-- 搜索栏 -->
    <div class="search-bar">
      <el-select
        v-model="query.status"
        placeholder="请选择状态"
        clearable
        style="width: 180px"
        @change="handleSearch"
      >
        <el-option label="待审核" :value="0" />
        <el-option label="已通过" :value="1" />
        <el-option label="已拒绝" :value="2" />
        <el-option label="已取消" :value="3" />
        <el-option label="已过期" :value="4" />
      </el-select>
      <el-button type="primary" @click="handleSearch">查询</el-button>
    </div>

    <!-- 表格 -->
    <el-table :data="tableData" v-loading="loading" stripe border>
      <el-table-column prop="lab_name" label="实验室" width="140" show-overflow-tooltip />
      <el-table-column label="预约类型" width="100">
        <template #default="{ row }">
          <el-tag :type="row.type === '设备' ? 'primary' : 'success'">{{ row.type }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="equipment_name" label="设备" width="140" show-overflow-tooltip>
        <template #default="{ row }">{{ row.equipment_name || '-' }}</template>
      </el-table-column>
      <el-table-column prop="date" label="日期" width="120" />
      <el-table-column label="预约时段" width="140">
        <template #default="{ row }">{{ row.start_time }} - {{ row.end_time }}</template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="120" show-overflow-tooltip>
        <template #default="{ row }">{{ row.remark || '-' }}</template>
      </el-table-column>
      <el-table-column label="预约状态" width="100">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="门禁密码" width="110">
        <template #default="{ row }">
          <span v-if="row.status === 1 && row.access_password" class="access-pwd">
            {{ row.access_password }}
          </span>
          <span v-else class="empty-text">-</span>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="100" fixed="right">
        <template #default="{ row }">
          <el-button
            v-if="row.status === 0 || row.status === 1"
            link
            type="danger"
            @click="handleCancel(row)"
          >
            取消
          </el-button>
          <span v-else>-</span>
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
        layout="total, sizes, prev, pager, next"
        background
        @size-change="loadData"
        @current-change="loadData"
      />
    </div>
  </el-card>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getReservationListApi, cancelReservationApi } from '@/api/reservation'

const loading = ref(false)
const tableData = ref([])
const total = ref(0)

const query = reactive({
  page: 1,
  page_size: 10,
  status: null,
  mine: true
})

const statusText = (s) => ['待审核', '已通过', '已拒绝', '已取消', '已过期'][s] ?? '-'
const statusTagType = (s) => ['warning', 'success', 'danger', 'info', 'info'][s] ?? 'info'

const loadData = async () => {
  loading.value = true
  try {
    const res = await getReservationListApi(query)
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

const handleCancel = (row) => {
  ElMessageBox.confirm('确定取消该预约吗？', '提示', { type: 'warning' })
    .then(async () => {
      const res = await cancelReservationApi(row.id)
      if (res.code === 200) {
        ElMessage.success(res.message || '取消成功')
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

.access-pwd {
  font-family: Consolas, Monaco, monospace;
  color: #409eff;
}

.empty-text {
  color: #c0c4cc;
}
</style>
