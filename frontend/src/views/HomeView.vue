<template>
  <div class="page">
    <!-- ── 首屏 hero：大标题 + 实时统计 + 双 CTA + 真实物品照拼贴（40px 蓝网格向下渐隐） ── -->
    <section class="hero grid-hero">
      <div class="hero-copy">
        <h1 class="st-display hero-title">拾回，<br />让失物更快回家</h1>
        <div class="hero-stats">
          <div class="stat"><b>{{ items.length }}</b><span>启事记录</span></div>
          <div class="stat"><b>{{ foundCount }}</b><span>拾物在架</span></div>
          <div class="stat"><b>{{ lostCount }}</b><span>寻物在寻</span></div>
        </div>
        <div class="hero-cta">
          <el-button type="primary" size="large" @click="$router.push('/publish')">发布启事</el-button>
          <el-button size="large" @click="scrollToList">浏览失物</el-button>
        </div>
      </div>

      <!-- 真实物品照拼贴：主卡 + 两张侧卡，白卡双段阴影 -->
      <div v-if="collage.length" class="hero-collage">
        <div class="collage-card collage-main st-card">
          <img :src="collage[0].image_path" :alt="collage[0].category" />
          <div class="collage-cap">
            <span class="mini-badge" :class="collage[0].type">{{ collage[0].type === 'found' ? '拾物' : '寻物' }}</span>
            <b>{{ collage[0].category }}</b>
            <span class="collage-loc">{{ collage[0].location }}</span>
          </div>
        </div>
        <div class="collage-side">
          <div v-for="it in collage.slice(1, 3)" :key="it.id" class="collage-card st-card">
            <img :src="it.image_path" :alt="it.category" />
            <div class="collage-cap">
              <span class="mini-badge" :class="it.type">{{ it.type === 'found' ? '拾物' : '寻物' }}</span>
              <b>{{ it.category }}</b>
              <span class="collage-loc">{{ it.location }}</span>
            </div>
          </div>
        </div>
      </div>
    </section>

    <!-- ── 列表区锚点 ── -->
    <div id="list-anchor"></div>

    <!-- 分节标题 -->
    <div class="list-head">
      <div class="icon-block">
        <svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="7" /><path d="m20 20-3.5-3.5" /></svg>
      </div>
      <h2 class="st-heading">最新启事</h2>
      <span class="muted list-count">{{ items.length }} 条 · 实时</span>
    </div>

    <!-- 搜索条：白卡命令栏，内嵌输入 + 主行动按钮 -->
    <div class="search-card">
      <el-input v-model="q" class="search-input" placeholder="试试搜：书包落自习室（语义搜索）" clearable @keyup.enter="doSearch" />
      <el-button type="primary" @click="doSearch">搜索</el-button>
    </div>

    <div class="filters">
      <el-radio-group v-model="type" size="small" @change="load">
        <el-radio-button value="">全部</el-radio-button>
        <el-radio-button value="found">拾物</el-radio-button>
        <el-radio-button value="lost">寻物</el-radio-button>
      </el-radio-group>
      <el-select v-model="category" placeholder="类别" clearable filterable allow-create
        default-first-option size="small" style="width:130px" @change="load">
        <el-option v-for="c in categories" :key="c" :label="c" :value="c" />
      </el-select>
      <el-select v-model="location" placeholder="地点" clearable size="small" style="width:120px" @change="load">
        <el-option v-for="l in locations" :key="l" :label="l" :value="l" />
      </el-select>
    </div>

    <el-alert v-if="searched" :title="`语义搜索完成：找到 ${results.length} 条结果`" type="info" :closable="false" style="margin:16px 0 20px" />

    <div class="card-grid">
      <ItemCard v-for="it in (searched ? results : items)" :key="it.id" :item="it" />
    </div>
    <el-empty v-if="!(searched ? results : items).length" description="暂无失物记录" />

    <!-- 页脚 -->
    <footer class="home-foot">
      <span>拾回 · 校园失物智能协寻平台（甜城杯参赛演示）</span>
      <span class="foot-note">演示数据均虚构 · 本地运行无外部依赖</span>
    </footer>
  </div>
</template>

<script setup>
import { computed, onMounted, ref } from 'vue'
import api from '../api'
import ItemCard from '../components/ItemCard.vue'

const q = ref('')
const type = ref('')
const category = ref('')
const location = ref('')
const items = ref([])
const results = ref([])
const searched = ref(false)

// 类别选项动态化：预置 + 库里出现过的自定义类别（含他人发布的新类别）
const categories = ref(['双肩包', '手提包', '雨伞', '校园卡', '水杯', '水瓶', '耳机', '笔记本电脑', '手机', '书本'])
const locations = ['图书馆', '图书馆三楼', '食堂', '教学楼', '教室', '宿舍', '操场', '自习室']

// hero 实时统计与拼贴（取带图物品前 3 条，主卡优先）
const foundCount = computed(() => items.value.filter((i) => i.type === 'found').length)
const lostCount = computed(() => items.value.filter((i) => i.type === 'lost').length)
const collage = computed(() => items.value.filter((i) => i.image_path).slice(0, 3))

async function loadCategories() {
  try {
    const { data } = await api.categories()
    categories.value = [...new Set([...(data.categories || []), ...categories.value])]
  } catch { /* 预置列表兜底 */ }
}

async function load() {
  searched.value = false
  const { data } = await api.listItems({
    type: type.value || undefined,
    category: category.value || undefined,
    location: location.value || undefined,
  })
  items.value = data
}

async function doSearch() {
  if (!q.value.trim()) { searched.value = false; return }
  const { data } = await api.search(q.value.trim())
  results.value = data
  searched.value = true
}

function scrollToList() {
  document.getElementById('list-anchor')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
}

onMounted(() => {
  load()
  loadCategories()
})
</script>

<style scoped>
/* ── hero：左文案 + 右拼贴，40px 蓝网格向下渐隐（grid-hero 全局类） ── */
.hero {
  display: grid;
  grid-template-columns: minmax(0, 1.1fr) minmax(0, 1fr);
  gap: 48px;
  align-items: center;
  padding: 56px 0 48px;
}
.hero-title { font-size: clamp(38px, 5.5vw, 56px); }

/* 实时统计：Inter 大数字 + 弱标签 */
.hero-stats { display: flex; gap: 40px; margin: 24px 0 30px; }
.stat b {
  display: block;
  font-family: var(--st-font-ui);
  font-size: 30px; font-weight: 700;
  letter-spacing: -0.03em; line-height: 1;
  color: var(--st-navy);
}
.stat span { font-size: 13px; color: var(--st-muted); }

.hero-cta { display: flex; gap: 12px; }

/* ── 物品照拼贴：主卡（4:5 高图）+ 侧卡两张（3:2 短卡），高度全部由内容决定 ── */
.hero-collage {
  display: grid;
  grid-template-columns: 1.15fr 1fr;
  gap: 14px;
  align-items: start;          /* 两列各自按内容高度，不互相拉伸 */
}
.collage-card {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 10px;
}
.collage-main img {
  width: 100%;
  aspect-ratio: 4 / 5;         /* 主卡：高图比例，卡高=图高+标签，无空段 */
  object-fit: cover;
  border-radius: 6px;
  display: block;
}
.collage-side {
  display: grid;
  gap: 14px;
}
.collage-side .collage-card img {
  width: 100%;
  aspect-ratio: 16 / 9;        /* 侧卡：横短图比例，自适应内容高 */
  object-fit: cover;
  border-radius: 6px;
  display: block;
}

/* 拼贴卡说明行：徽章 + 类别 + 地点 */
.collage-cap {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 0 2px;
  min-height: 20px;
}
.collage-cap b {
  font-family: var(--st-font-ui);
  font-size: 14px; font-weight: 600;
  color: var(--st-navy);
}
.collage-loc {
  font-size: 12px; color: var(--st-muted);
  margin-left: auto;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
  max-width: 40%;
}
.mini-badge {
  font-size: 11px; font-weight: 600;
  border-radius: 6px;
  padding: 1px 7px;
  flex: none;
}
.mini-badge.found { background: var(--st-green-bg); color: var(--st-green); }
.mini-badge.lost { background: var(--st-amber-bg); color: var(--st-amber); }

/* ── 分节标题 ── */
.list-head {
  display: flex;
  align-items: center;
  gap: 14px;
  margin: 0 0 16px;
}
.list-count { margin-left: auto; }

/* ── 搜索条：白色命令栏（内嵌输入框去描边） ── */
.search-card {
  display: flex;
  gap: 10px;
  align-items: center;
  background: var(--st-white);
  border-radius: 12px;
  box-shadow: var(--st-shadow-card);
  padding: 8px;
  margin: 0 0 16px;
  transition: box-shadow 300ms ease-out;
}
.search-card:focus-within { box-shadow: var(--st-shadow-card-hover), 0 0 0 4px var(--st-purple-12); }
.search-card .search-input { flex: 1; }
.search-card :deep(.el-input__wrapper) {
  background: transparent !important;
  box-shadow: none !important;
  padding: 8px 12px;
}

.filters { display: flex; gap: 12px; margin: 0 0 24px; flex-wrap: wrap; align-items: center; }

/* 物品卡网格：自适应列；每行卡片等高拉齐（竖图卡高、横图卡底对齐补白） */
.card-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
  grid-auto-rows: 1fr;
  gap: 20px;
}
.card-grid :deep(.item-card) {
  display: flex;
  flex-direction: column;
}
.card-grid :deep(.item-card .body) {
  flex: 1;
  display: flex;
  flex-direction: column;
  margin-top: auto;
}

/* ── 页脚 ── */
.home-foot {
  display: flex;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  border-top: 1px solid var(--st-border);
  margin-top: 44px;
  padding-top: 16px;
  font-size: 13px;
  color: var(--st-ink);
}
.foot-note { color: var(--st-muted); }

/* 窄屏：hero 单列，拼贴转窄 */
@media (max-width: 920px) {
  .hero {
    grid-template-columns: 1fr;
    gap: 32px;
    padding: 40px 0 36px;
  }
  .hero-collage { max-width: 460px; }
}
</style>
