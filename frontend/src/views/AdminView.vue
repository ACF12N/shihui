<template>
  <div class="page" v-if="stats">
    <h1 class="st-heading admin-title">运行统计</h1>

    <!-- KPI：四张白卡，找回率用品牌蓝做唯一强调 -->
    <div class="kpi-grid">
      <div class="st-card kpi">
        <b>{{ stats.total_items }}</b><span>物品总数</span>
      </div>
      <div class="st-card kpi">
        <b>{{ stats.found_count }}</b><span>拾物</span>
      </div>
      <div class="st-card kpi">
        <b>{{ stats.lost_count }}</b><span>寻物</span>
      </div>
      <div class="st-card kpi kpi-accent">
        <b>{{ (stats.recovery_rate * 100).toFixed(1) }}%</b><span>找回率</span>
      </div>
    </div>

    <!-- 物品管理：admin 可删除任意物品（级联清理认领/匹配记录） -->
    <div class="st-card table-card manage-card">
      <h4 class="sec-title">物品管理 <span class="muted manage-count">{{ items.length }} 条</span></h4>
      <el-table :data="items" size="small">
        <el-table-column prop="id" label="#" width="52" />
        <el-table-column label="类型" width="76">
          <template #default="{ row }">
            <span class="type-badge" :class="row.type">{{ row.type === 'found' ? '拾物' : '寻物' }}</span>
          </template>
        </el-table-column>
        <el-table-column prop="category" label="类别" min-width="90" />
        <el-table-column prop="color" label="颜色" width="76" />
        <el-table-column prop="location" label="地点" min-width="100" />
        <el-table-column prop="status" label="状态" width="90" />
        <el-table-column prop="owner_username" label="发布者" width="110" />
        <el-table-column label="发生时间" width="150">
          <template #default="{ row }">
            <span class="mono-time">{{ fmtTime(row.occurred_at) }}</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="80" fixed="right">
          <template #default="{ row }">
            <el-button type="danger" link size="small" @click="askDelete(row)">删除</el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>

    <div class="st-card table-card">
      <h4 class="sec-title">按类别统计</h4>
      <el-table :data="stats.category_stats" size="small">
        <el-table-column prop="category" label="类别" />
        <el-table-column prop="count" label="数量" width="90" />
      </el-table>

      <h4 class="sec-title" style="margin-top:24px">按状态统计</h4>
      <el-table :data="stats.status_stats" size="small">
        <el-table-column prop="status" label="状态" />
        <el-table-column prop="count" label="数量" width="90" />
      </el-table>

      <div class="muted foot">
        用户数 {{ stats.user_count }} · 匹配记录 {{ stats.match_count }} · 已认领 {{ stats.claimed_count }} 件
      </div>
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import api from '../api'

const stats = ref(null)
const items = ref([])

function fmtTime(s) { return (s || '').replace('T', ' ').slice(5, 16) }

async function loadAll() {
  try {
    const [s, i] = await Promise.all([api.stats(), api.adminItems()])
    stats.value = s.data
    items.value = i.data
  } catch { /* 403 由拦截器提示 */ }
}

async function askDelete(row) {
  try {
    await ElMessageBox.confirm(
      `确定删除「${row.category}」（#${row.id}，${row.type === 'found' ? '拾物' : '寻物'}，发布者 ${row.owner_username}）？` +
      '关联的认领与匹配记录将一并清理。',
      '删除物品',
      { confirmButtonText: '删除', cancelButtonText: '取消', type: 'warning' },
    )
  } catch { return }  // 用户取消
  try {
    await api.adminDeleteItem(row.id)
    ElMessage.success(`已删除 #${row.id} 及其关联记录`)
    loadAll()
  } catch { /* 失败详情由拦截器统一提示 */ }
}

onMounted(loadAll)
</script>

<style scoped>
.admin-title { margin: 24px 0 20px; }

/* KPI：白卡数字组，Inter 大数字海军蓝 */
.kpi-grid {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 16px;
  margin-bottom: 20px;
}
.kpi {
  padding: 20px 16px;
  text-align: center;
  display: flex; flex-direction: column; gap: 4px;
}
.kpi b {
  font-family: var(--st-font-ui);
  font-size: 32px; font-weight: 700;
  letter-spacing: -0.03em; line-height: 1;
  color: var(--st-navy);
}
.kpi span { font-size: 13px; color: var(--st-muted); }
.kpi-accent b { color: var(--st-purple); }

/* 表格卡 */
.table-card { padding: 20px 24px 24px; margin-bottom: 20px; }
.sec-title {
  font-family: var(--st-font-ui);
  font-size: 17px; font-weight: 700;
  letter-spacing: -0.01em;
  color: var(--st-navy);
  margin: 0 0 12px;
}
.foot { margin-top: 16px; }

/* 物品管理 */
.manage-card { padding-bottom: 12px; }
.manage-count { font-size: 13px; font-weight: 400; margin-left: 8px; }
.mono-time { font-family: var(--st-font-mono); font-size: 12px; color: var(--st-ink); }
.type-badge {
  font-size: 12px; font-weight: 600;
  border-radius: 6px;
  padding: 1px 7px;
}
.type-badge.found { background: var(--st-green-bg); color: var(--st-green); }
.type-badge.lost { background: var(--st-amber-bg); color: var(--st-amber); }
</style>
