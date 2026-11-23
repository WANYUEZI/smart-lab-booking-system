<template>
  <el-card>
    <template #header>
      <div class="card-header">预约审核</div>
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
      <el-table-column label="预约人" width="150">
        <template #default="{ row }">
          <div class="user-cell">
            <span>{{ row.user_name || '-' }}</span>
            <span class="phone">{{ row.user_phone || '未填写电话' }}</span>
          </div>
        </template>
      </el-table-column>
      <el-table-column prop="lab_name" label="实验室" width="130" show-overflow-tooltip />
      <el-table-column label="预约类型" width="90">
        <template #default="{ row }">
          <el-tag :type="row.type === '设备' ? 'primary' : 'success'">{{ row.type }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column prop="equipment_name" label="设备" width="120" show-overflow-tooltip>
        <template #default="{ row }">{{ row.equipment_name || '-' }}</template>
      </el-table-column>
      <el-table-column prop="date" label="日期" width="110" />
      <el-table-column label="预约时段" width="135">
        <template #default="{ row }">{{ row.start_time }} - {{ row.end_time }}</template>
      </el-table-column>
      <el-table-column label="人数" width="70" align="center">
        <template #default="{ row }">{{ row.people_count || 1 }}</template>
      </el-table-column>
      <el-table-column prop="remark" label="备注" min-width="110" show-overflow-tooltip>
        <template #default="{ row }">{{ row.remark || '-' }}</template>
      </el-table-column>
      <el-table-column label="门禁密码" width="110">
        <template #default="{ row }">
          <span v-if="row.access_password" class="access-pwd">{{ row.access_password }}</span>
          <span v-else class="empty-text">未设置</span>
        </template>
      </el-table-column>
      <el-table-column label="预约状态" width="90">
        <template #default="{ row }">
          <el-tag :type="statusTagType(row.status)">{{ statusText(row.status) }}</el-tag>
        </template>
      </el-table-column>
      <el-table-column label="操作" width="140" fixed="right">
        <template #default="{ row }">
          <template v-if="row.status === 0">
            <el-button link type="success" @click="handleAudit(row, 1)">通过</el-button>
            <el-button link type="danger" @click="handleAudit(row, 2)">拒绝</el-button>
          </template>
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
import { getReservationListApi, auditReservationApi } from '@/api/reservation'

const loading = ref(false)
const tableData = ref([])
const total = ref(0)

const query = reactive({
  page: 1,
  page_size: 10,
  status: null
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

const handleAudit = async (row, status) => {
  if (status === 1) {
    // 通过时可以填写门禁密码，留空则不下发
    let password = ''
    try {
      const { value } = await ElMessageBox.prompt(
        `确定通过 ${row.user_name || '该用户'} ${row.date} ${row.start_time}-${row.end_time} 的预约吗？\n可在下面填写门禁密码，留空则不下发。`,
        '通过预约',
        {
          type: 'success',
          confirmButtonText: '通过并保存',
          cancelButtonText: '取消',
          inputPlaceholder: '门禁密码（选填，例如 1234#）',
          inputValidator: (v) => (v || '').length <= 50 || '最多 50 个字符'
        }
      )
      password = (value || '').trim()
    } catch {
      return
    }
    await submitAudit(row, 1, password)
    return
  }

  try {
    await ElMessageBox.confirm('确定拒绝该预约吗？', '提示', {
      type: 'warning',
      confirmButtonText: '拒绝',
      cancelButtonText: '取消'
    })
  } catch {
    return
  }
  await submitAudit(row, 2, null)
}

const submitAudit = async (row, status, accessPassword) => {
  const res = await auditReservationApi(row.id, {
    status,
    access_password: accessPassword
  })
  if (res.code === 200) {
    ElMessage.success(
      status === 1 ? (accessPassword ? '已通过，门禁密码已保存' : '已通过') : '已拒绝'
    )
    loadData()
  }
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

.user-cell {
  display: flex;
  flex-direction: column;
  line-height: 1.4;
}

.phone {
  font-size: 12px;
  color: #909399;
}

.access-pwd {
  font-family: Consolas, Monaco, monospace;
  color: #409eff;
}

.empty-text {
  color: #c0c4cc;
}

.pagination {
  display: flex;
  justify-content: flex-end;
  margin-top: 16px;
}
</style>
