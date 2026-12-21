<template>
  <div class="page" v-if="item">
    <div class="st-card detail-card">
      <div class="hero-frame">
        <img v-if="item.image_path" :src="item.image_path" alt="物品图片" />
        <div v-else class="no-img muted">未附照片</div>
      </div>
      <div class="head">
        <span class="type-badge" :class="item.type">{{ item.type === 'found' ? '拾物' : '寻物' }}</span>
        <span class="status">{{ item.status }}</span>
      </div>
      <h3 class="cat">{{ item.category }}</h3>
      <el-descriptions :column="1" border size="small" style="margin-top:12px">
        <el-descriptions-item label="颜色">{{ item.color || '—' }}</el-descriptions-item>
        <el-descriptions-item label="品牌">{{ item.brand || '—' }}</el-descriptions-item>
        <el-descriptions-item label="地点">{{ item.location || '—' }}</el-descriptions-item>
        <el-descriptions-item label="发生时间">{{ item.occurred_at?.replace('T', ' ') }}</el-descriptions-item>
        <el-descriptions-item label="描述">{{ item.description || '—' }}</el-descriptions-item>
      </el-descriptions>
    </div>

    <!-- 发起认领（仅 found 且待认领） -->
    <div v-if="item.type === 'found' && item.status === '待认领'">
      <el-button v-if="!claim" type="primary" style="width:100%;margin-top:20px"
        :loading="claiming" @click="startClaim">这是我的，发起认领</el-button>

      <div v-else class="st-card qa-box">
        <h4>特征问答（防冒领：只有真主人答得对）</h4>
        <div v-for="(qa, i) in claim.qa_snapshot" :key="i" class="qa-item">
          <div class="q">第{{ i + 1 }}问：{{ qa.question }}</div>
          <el-input v-model="answers[i]" placeholder="请输入你的答案" />
          <el-tag v-if="qa.correct === true" type="success" size="small">答对</el-tag>
          <el-tag v-else-if="qa.correct === false" type="danger" size="small">答错</el-tag>
        </div>
        <el-button type="primary" style="width:100%;margin-top:10px" @click="submitAnswers">
          提交答案
        </el-button>
        <div class="muted center" style="margin-top:8px">当前认领状态：{{ claim.status }}</div>
      </div>
    </div>

    <div v-else-if="item.type === 'found'" class="muted center" style="margin-top:20px">
      该物品当前状态：{{ item.status }}，不可发起认领
    </div>
  </div>
</template>

<script setup>
import { onMounted, ref, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { useRoute } from 'vue-router'
import api from '../api'

const route = useRoute()
const item = ref(null)
const claim = ref(null)
const answers = ref([])
const claiming = ref(false)

async function startClaim() {
  claiming.value = true
  try {
    const { data } = await api.createClaim({ item_id: Number(route.params.id) })
    claim.value = data
    answers.value = new Array(data.qa_snapshot?.length || 3).fill('')
    ElMessage.success('认领已发起，请回答 3 个特征问题')
  } finally { claiming.value = false }
}

async function submitAnswers() {
  if (answers.value.some((a) => !a.trim())) return ElMessage.warning('请回答全部问题')
  const { data } = await api.answerClaim(claim.value.id, answers.value)
  claim.value = data
  if (data.status === 'pending_admin') {
    ElMessage.success('三问全部答对！等待管理员确认交割')
  } else if (data.status === 'rejected') {
    ElMessage.error('有答案不正确，认领被驳回；可重新发起认领')
  }
}

async function load() {
  item.value = null
  claim.value = null
  answers.value = []
  const { data } = await api.getItem(route.params.id)
  item.value = data
}

onMounted(load)
// 同组件路由参数变化（/item/1 → /item/3）时重新加载
watch(() => route.params.id, (id) => { if (id && route.path.startsWith('/item/')) load() })
</script>

<style scoped>
/* 详情页：物品信息白卡 + 认领问答白卡 */
.detail-card { padding: 20px; }

.hero-frame {
  max-height: 420px;          /* 大图上限，避免超长图占满整屏 */
  border-radius: 8px;
  overflow: hidden;
  background: var(--st-canvas);
  display: flex;
  justify-content: center;
}
.hero-frame img {
  display: block;
  width: auto;
  height: auto;
  max-width: 100%;
  max-height: 420px;          /* 完整显示原图比例，不裁切 */
  object-fit: contain;
  border-radius: 6px;
}
.no-img { min-height: 160px; display: flex; align-items: center; justify-content: center; }

.head {
  display: flex; align-items: center; justify-content: space-between;
  margin-top: 20px;
}

.type-badge {
  font-size: 12px; font-weight: 600;
  border-radius: 6px;
  padding: 2px 8px;
}
.type-badge.found { background: var(--st-green-bg); color: var(--st-green); }
.type-badge.lost { background: var(--st-amber-bg); color: var(--st-amber); }

.status { font-size: 12px; color: var(--st-muted); }

.cat {
  font-family: var(--st-font-ui);
  font-size: 24px; font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--st-navy);
  margin: 16px 0 4px;
}

/* 问答卡 */
.qa-box { margin-top: 20px; }
.qa-box h4 {
  margin: 0 0 4px;
  font-family: var(--st-font-ui);
  font-size: 17px; font-weight: 700;
  color: var(--st-navy);
}
.qa-item { margin: 16px 0; display: flex; flex-direction: column; align-items: flex-start; gap: 8px; }
.qa-item .q { font-size: 14px; font-weight: 600; color: var(--st-ink); }
.qa-item .el-tag { align-self: flex-start; }
</style>
