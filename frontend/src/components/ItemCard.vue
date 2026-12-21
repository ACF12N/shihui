<template>
  <div class="st-card st-card--hover item-card" @click="$router.push(`/item/${item.id}`)">
    <div class="photo-frame" :class="{ 'is-portrait': portrait }">
      <img v-if="item.image_path" :src="item.image_path" alt="物品图片" @load="onImgLoad" @error="portrait = false" />
      <div v-else class="empty">未附照片</div>
    </div>

    <div class="body">
      <div class="type-row">
        <span class="type-badge" :class="item.type">{{ item.type === 'found' ? '拾物' : '寻物' }}</span>
        <span class="status">{{ item.status }}</span>
      </div>
      <h3 class="cat">{{ item.category || '未分类' }}</h3>
      <div class="color-line">
        <span class="dot" :data-c="item.color"></span>{{ item.color || '颜色未知' }}
      </div>
      <p class="desc">{{ item.description }}</p>
      <div class="meta">
        <span>{{ item.location || '未知地点' }}</span>
        <span class="meta-time">{{ fmt(item.occurred_at) }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref } from 'vue'

defineProps({ item: { type: Object, required: true } })
function fmt(s) { return (s || '').replace('T', ' ').slice(5, 16) }

// 图片加载后判断方向：竖图（高>宽）用更高的展示比例，横图用 4:3
const portrait = ref(false)
function onImgLoad(e) {
  const img = e.target
  portrait.value = img.naturalHeight > img.naturalWidth
}
</script>

<style scoped>
/* 物品卡：白卡 12px 圆角 + 两段阴影，hover 上浮（st-card--hover 提供） */
.item-card {
  padding: 16px;
  cursor: pointer;
}

/* 照片：8px 圆角浅灰底，高度按图片方向自适应
   - 横图：4:3 比例完整显示（不裁切）
   - 竖图：给更高的展示区（3:4），等比 contain 完整呈现
   - grid 行内由 grid-auto-rows: 1fr 拉齐，卡片底部对齐 */
.photo-frame {
  position: relative;
  border-radius: 8px;
  overflow: hidden;
  margin-bottom: 14px;
  background: var(--st-canvas);
  aspect-ratio: 4 / 3;      /* 横图基准 */
}
.photo-frame::after {
  content: '';
  position: absolute;
  inset: 0;
  pointer-events: none;
  background: var(--st-canvas);  /* contain 模式下的留白与画布同色 */
}
.photo-frame img {
  position: relative;
  z-index: 1;
  width: 100%; height: 100%;
  object-fit: contain;       /* 完整显示原图比例，不再裁半张 */
  display: block;
}
/* 竖图：切换到更高的展示比例 3:4，完整容纳 */
.photo-frame.is-portrait {
  aspect-ratio: 3 / 4;
}
.photo-frame .empty {
  position: absolute;
  inset: 0;
  display: flex; align-items: center; justify-content: center;
  color: var(--st-muted); font-size: 13px;
  z-index: 1;
}

.type-row { display: flex; justify-content: space-between; align-items: center; }

/* 类型徽章：语义浅底深字（拾物=绿 / 寻物=琥珀），非品牌色 */
.type-badge {
  font-size: 12px; font-weight: 600;
  border-radius: 6px;
  padding: 2px 8px;
}
.type-badge.found { background: var(--st-green-bg); color: var(--st-green); }
.type-badge.lost { background: var(--st-amber-bg); color: var(--st-amber); }

.status { font-size: 12px; color: var(--st-muted); }

/* 类别名：Inter 粗体海军蓝，紧字距 */
.cat {
  font-family: var(--st-font-ui);
  font-size: 18px; font-weight: 700;
  letter-spacing: -0.01em;
  color: var(--st-navy);
  margin: 12px 0 6px;
}

.color-line { display: flex; align-items: center; gap: 8px; font-size: 13px; color: var(--st-ink); }
.dot {
  width: 10px; height: 10px; border-radius: 5px;
  background: var(--st-border);
  flex: none;
}
.dot[data-c='黑色'], .dot[data-c='黑'] { background: #1a2b3c; }
.dot[data-c='白色'], .dot[data-c='白'] { background: #ffffff; border: 1px solid var(--st-border); }
.dot[data-c='红色'], .dot[data-c='红'] { background: #d64550; }
.dot[data-c='蓝色'], .dot[data-c='蓝'] { background: #3b7ddd; }
.dot[data-c='绿色'], .dot[data-c='绿'] { background: #22a06b; }
.dot[data-c='黄色'], .dot[data-c='黄'] { background: #e5a93d; }
.dot[data-c='棕色'], .dot[data-c='棕'] { background: #8b5a2b; }
.dot[data-c='粉色'], .dot[data-c='粉'] { background: #eb9bb8; }
.dot[data-c='紫色'], .dot[data-c='紫'] { background: #7a5fbf; }
.dot[data-c='银色'] { background: #b8bec8; }
.dot[data-c='灰色'], .dot[data-c='灰'] { background: #8a94a6; }

.desc {
  margin: 10px 0 12px;
  font-size: 14px; line-height: 1.6;
  color: var(--st-ink);
  display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden;
}

/* 分隔线 + 元信息 */
.meta {
  display: flex; justify-content: space-between;
  padding-top: 12px;
  border-top: 1px solid var(--st-border);
  font-size: 12px; color: var(--st-muted);
}
.meta-time { font-family: var(--st-font-mono); letter-spacing: 0; }
</style>
