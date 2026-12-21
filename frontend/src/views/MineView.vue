<template>
  <div class="page">
    <h1 class="st-heading mine-title">我的</h1>
    <el-tabs v-model="tab" @tab-change="load">
      <el-tab-pane label="匹配推送" name="matches">
        <el-empty v-if="!matches.length" description="暂无匹配（发布后系统自动匹配，得分≥0.75 才推送）" />
        <el-card v-for="m in matches" :key="m.id" shadow="never" style="margin-bottom:12px">
          <div class="match-row">
            <div>
              寻物 #{{ m.item_id_lost }} ⇄ 拾物 #{{ m.item_id_found }}
            </div>
            <div>
              <el-tag type="warning" size="small">匹配得分 {{ Number(m.score).toFixed(3) }}</el-tag>
            </div>
          </div>
          <div class="btns">
            <el-button size="small" @click="$router.push(`/item/${m.item_id_lost}`)">看寻物</el-button>
            <el-button size="small" type="primary" @click="$router.push(`/item/${m.item_id_found}`)">看拾物</el-button>
          </div>
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="我的认领" name="claims">
        <el-empty v-if="!claims.length" description="暂无认领记录" />
        <el-card v-for="c in claims" :key="c.id" shadow="never" style="margin-bottom:12px">
          <div class="match-row">
            <span>认领物品 #{{ c.item_id }}</span>
            <el-tag size="small" :type="claimTag(c.status)">{{ claimText(c.status) }}</el-tag>
          </div>
          <div class="muted">发起时间：{{ c.created_at?.replace('T', ' ').slice(0, 16) }}</div>
          <div class="btns">
            <el-button size="small" @click="$router.push(`/item/${c.item_id}`)">查看物品</el-button>
          </div>
        </el-card>
      </el-tab-pane>

      <el-tab-pane label="站内消息" name="messages">
        <el-empty v-if="!messages.length" description="暂无消息" />
        <el-card v-for="m in messages" :key="m.id" shadow="never" style="margin-bottom:12px">
          <div class="match-row">
            <el-tag size="small" :type="m.type === 'push' ? 'warning' : 'info'">
              {{ m.type === 'push' ? '匹配推送' : '系统' }}
            </el-tag>
            <span>
              <el-tag size="small" :type="m.is_read ? 'info' : 'success'"
                style="cursor: pointer" @click="markRead(m)">
                {{ m.is_read ? '已读' : '未读' }}
              </el-tag>
              <span class="muted" style="margin-left:6px">{{ m.created_at?.replace('T', ' ').slice(0, 16) }}</span>
            </span>
          </div>
          <div style="margin-top:6px; font-size:14px">{{ m.content }}</div>
        </el-card>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import api from '../api'

const tab = ref('matches')
const matches = ref([])
const claims = ref([])
const messages = ref([])

const claimStatusMap = {
  pending: ['待答题', 'info'],
  rejected: ['已驳回', 'danger'],
  pending_admin: ['待管理员确认', 'warning'],
  granted: ['认领成功', 'success'],
}
const claimText = (s) => claimStatusMap[s]?.[0] || s
const claimTag = (s) => claimStatusMap[s]?.[1] || 'info'

async function load() {
  if (tab.value === 'matches') matches.value = (await api.myMatches()).data
  if (tab.value === 'claims') claims.value = (await api.myClaims()).data
  if (tab.value === 'messages') messages.value = (await api.myMessages()).data
}

async function markRead(m) {
  if (m.is_read) return
  try {
    await api.markRead(m.id)
    m.is_read = true
  } catch {
    // 失败详情由拦截器统一提示
  }
}

onMounted(load)
</script>

<style scoped>
.mine-title { margin: 24px 0 20px; }
.match-row {
  display: flex; justify-content: space-between; align-items: center;
  color: var(--st-navy); font-weight: 600; font-size: 14px;
}
.btns { margin-top: 12px; display: flex; gap: 12px; }
</style>
