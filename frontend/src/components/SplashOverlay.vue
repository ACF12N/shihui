<template>
  <div class="splash" :class="{ leaving }" role="presentation" aria-label="拾回开屏动画，轻触任意处跳过" @click="skip">
    <div class="splash-grid" aria-hidden="true"></div>
    <div class="splash-glow" aria-hidden="true"></div>

    <!-- 三幕叙事：失物散落 → AI 检测框锁定 → 向中心聚合成「拾」字 logo -->
    <div class="stage" aria-hidden="true">
      <div v-for="it in items" :key="it.name" class="item" :style="it.style">
        <svg class="item-icon" viewBox="0 0 48 48" width="44" height="44" v-html="it.svg"></svg>
        <div class="detect-box">
          <span class="detect-tag">{{ it.name }}<span class="conf">{{ it.conf }}</span></span>
        </div>
      </div>

      <div class="logo">拾</div>
      <h1 class="brand-name">拾回</h1>
      <p class="slogan">让每一件失物回家</p>
    </div>

    <div class="progress" aria-hidden="true"><i></i></div>
    <p class="foot">校园失物智能协寻平台</p>
    <p class="skip-hint">轻触任意处跳过</p>
  </div>
</template>

<script setup>
import { onBeforeUnmount, onMounted, ref } from 'vue'

const emit = defineEmits(['done'])
const leaving = ref(false)
let timers = []

// 置信度取自 ai/detect 样张实测（backpack 0.594 / umbrella 0.874 / cup 0.941）
const items = [
  {
    name: '双肩包', conf: '0.59',
    style: { left: '18%', '--d': '50ms', '--b': '850ms' },
    svg: '<path d="M18 15v-3a6 6 0 0 1 12 0v3" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>'
      + '<rect x="10" y="15" width="28" height="26" rx="7" fill="none" stroke="currentColor" stroke-width="2.2"/>'
      + '<rect x="16" y="26" width="16" height="11" rx="3" fill="none" stroke="currentColor" stroke-width="2.2"/>',
  },
  {
    name: '雨伞', conf: '0.87',
    style: { left: '50%', '--d': '200ms', '--b': '1100ms' },
    svg: '<path d="M24 5v3" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>'
      + '<path d="M6 26a18 18 0 0 1 36 0" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>'
      + '<path d="M6 26q4.5 5 9 0q4.5 5 9 0q4.5 5 9 0q4.5 5 9 0" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/>'
      + '<path d="M24 26v12a4 4 0 0 0 8 0" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>',
  },
  {
    name: '水杯', conf: '0.91',
    style: { left: '82%', '--d': '350ms', '--b': '1350ms' },
    svg: '<rect x="13" y="7" width="22" height="5" rx="2" fill="none" stroke="currentColor" stroke-width="2.2"/>'
      + '<path d="M15 12h18l-2 26a4 4 0 0 1-4 4h-6a4 4 0 0 1-4-4z" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linejoin="round"/>'
      + '<path d="M16 24h16" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"/>',
  },
]

onMounted(() => {
  timers = [
    setTimeout(() => { leaving.value = true }, 2950),
    setTimeout(() => emit('done'), 3350),
  ]
})

function skip() {
  if (leaving.value) return
  timers.forEach(clearTimeout)
  leaving.value = true
  timers = [setTimeout(() => emit('done'), 250)]
}

onBeforeUnmount(() => timers.forEach(clearTimeout))
</script>

<style scoped>
/* 开屏叙事：科技蓝渐变 + 40px 网格 + 三幕 SVG；动效以 opacity/transform 为主 */
.splash {
  position: fixed; inset: 0; z-index: 9999;
  background: linear-gradient(160deg, #1677ff 0%, #00c6ff 100%);
  font-family: var(--st-font-ui);
  cursor: pointer;
  opacity: 1;
  transition: opacity 350ms ease-out;
  user-select: none;
  -webkit-user-select: none;
}
.splash.leaving { opacity: 0; pointer-events: none; }

/* 与首屏 hero 同源的 40px 网格，蓝底上换白色低透明度 */
.splash-grid {
  position: absolute; inset: 0; pointer-events: none;
  background-image:
    linear-gradient(rgba(255, 255, 255, 0.07) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255, 255, 255, 0.07) 1px, transparent 1px);
  background-size: 40px 40px;
  -webkit-mask-image: linear-gradient(to bottom, rgba(0, 0, 0, 0.9), transparent 85%);
  mask-image: linear-gradient(to bottom, rgba(0, 0, 0, 0.9), transparent 85%);
}
/* 青/白只做渐变光斑，不单独大面积使用 */
.splash-glow {
  position: absolute; inset: 0; pointer-events: none;
  background:
    radial-gradient(480px 300px at 82% 12%, rgba(0, 212, 255, 0.20), transparent 70%),
    radial-gradient(560px 340px at 8% 88%, rgba(255, 255, 255, 0.10), transparent 70%);
}

.stage { position: absolute; inset: 0; }

/* 幕1：失物落下（--d 错峰）；1950ms 起幕3 聚合（left → 中心 + 缩小淡出） */
.item {
  position: absolute; top: 38%;
  width: 96px; height: 96px; margin-left: -48px;
  opacity: 0;
  animation:
    item-drop 550ms ease-out var(--d) forwards,
    item-gather 500ms ease-in 1950ms forwards;
}
.item-icon { display: block; margin: 26px auto 0; color: rgba(255, 255, 255, 0.92); }

/* 幕2：检测框锁定（--b 错峰）+ 类别/置信度标签 */
.detect-box {
  position: absolute; inset: 12px 14px;
  border: 1.5px solid rgba(255, 255, 255, 0.95);
  border-radius: 10px;
  opacity: 0;
  animation: box-lock 400ms ease-out var(--b) forwards;
}
.detect-tag {
  position: absolute; top: -25px; left: 50%; transform: translateX(-50%);
  white-space: nowrap; font-size: 11px; line-height: 1.4;
  padding: 2px 7px; border-radius: 5px;
  background: rgba(10, 37, 64, 0.38); color: #fff;
}
.conf { font-family: var(--st-font-mono); margin-left: 5px; opacity: 0.85; }

/* 幕3：logo 绽放 + 品牌名/slogan 上浮 */
.logo {
  position: absolute; left: 50%; top: calc(38% + 6px);
  width: 84px; height: 84px; margin-left: -42px;
  border-radius: 22px; background: #fff; color: #1677ff;
  display: flex; align-items: center; justify-content: center;
  font-size: 42px; font-weight: 700;
  box-shadow: 0 8px 40px rgba(10, 37, 64, 0.25), 0 0 0 8px rgba(255, 255, 255, 0.08);
  animation: logo-pop 500ms cubic-bezier(0.2, 0.9, 0.25, 1.12) 2250ms both;
}
.brand-name {
  position: absolute; left: 0; right: 0; top: calc(38% + 110px);
  text-align: center; color: #fff;
  font-size: 34px; font-weight: 700; letter-spacing: 0.08em; margin: 0;
  animation: rise 450ms ease-out 2400ms both;
}
.slogan {
  position: absolute; left: 0; right: 0; top: calc(38% + 158px);
  text-align: center; font-size: 14px; margin: 0;
  color: rgba(255, 255, 255, 0.85); letter-spacing: 0.12em;
  animation: rise 450ms ease-out 2520ms both;
}

.progress {
  position: absolute; left: 50%; bottom: 60px; margin-left: -64px;
  width: 128px; height: 2px; border-radius: 2px;
  background: rgba(255, 255, 255, 0.25); overflow: hidden;
}
.progress i { display: block; height: 100%; width: 0; background: #fff; animation: fill 2700ms linear 100ms forwards; }

.foot {
  position: absolute; left: 0; right: 0; bottom: 26px; margin: 0;
  text-align: center; font-size: 12px; color: rgba(255, 255, 255, 0.65);
  animation: rise 600ms ease-out 400ms both;
}
.skip-hint {
  position: absolute; top: 20px; right: 24px; margin: 0;
  font-size: 12px; color: rgba(255, 255, 255, 0.6);
  animation: rise 600ms ease-out 600ms both;
}

@keyframes item-drop {
  from { opacity: 0; transform: translateY(-36px); }
  to { opacity: 1; transform: translateY(0); }
}
@keyframes box-lock {
  from { opacity: 0; transform: scale(1.18); }
  to { opacity: 1; transform: scale(1); }
}
@keyframes item-gather {
  to { left: 50%; transform: scale(0.12); opacity: 0; }
}
@keyframes logo-pop {
  from { opacity: 0; transform: scale(0.3); }
  to { opacity: 1; transform: scale(1); }
}
@keyframes rise {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}
@keyframes fill { to { width: 100%; } }

/* 减弱动效偏好：直接呈现末帧 */
@media (prefers-reduced-motion: reduce) {
  .item, .detect-box, .logo, .brand-name, .slogan, .progress i, .foot, .skip-hint {
    animation-duration: 10ms !important;
    animation-delay: 0ms !important;
  }
}
</style>
