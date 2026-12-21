<template>
  <div class="app-shell">
    <header class="topbar">
      <div class="topbar-inner">
        <div class="brand" @click="$router.push('/home')">
          <span class="brand-logo">拾</span>
          <span class="brand-word">拾回</span>
          <span class="brand-sub">校园失物智能协寻</span>
        </div>
        <div class="topbar-right">
          <span v-if="store.isLogin" class="who">{{ store.user?.nickname || store.user?.username }}</span>
          <el-button v-if="store.isLogin" link size="small" @click="onLogout">退出</el-button>
        </div>
      </div>
    </header>

    <router-view v-slot="{ Component }">
      <transition name="page" mode="out-in">
        <component :is="Component" :key="$route.path" />
      </transition>
    </router-view>

    <nav v-if="$route.path !== '/login'" class="tabbar">
      <div class="tab" :class="{ on: $route.path === '/home' }" @click="$router.push('/home')">
        <span class="tab-text">首页</span>
      </div>
      <div class="tab" :class="{ on: $route.path === '/publish' }" @click="$router.push('/publish')">
        <span class="tab-text">发布</span>
      </div>
      <div class="tab" :class="{ on: $route.path === '/mine' }" @click="$router.push('/mine')">
        <span class="tab-text">我的</span>
      </div>
      <div v-if="store.isAdmin" class="tab" :class="{ on: $route.path === '/admin' }" @click="$router.push('/admin')">
        <span class="tab-text">统计</span>
      </div>
    </nav>

    <SplashOverlay v-if="showSplash" @done="onSplashDone" />
  </div>
</template>

<script setup>
import { onMounted, ref } from 'vue'
import { useUserStore } from './stores/user'
import SplashOverlay from './components/SplashOverlay.vue'

const store = useUserStore()

// 开屏只播一次：localStorage 记录已播；录屏/答辩前清除该键即可重现
const showSplash = ref(!localStorage.getItem('shihui_splash_seen'))

onMounted(() => {
  // 接管 index.html 的静态首帧（SplashOverlay 已同步渲染，无白屏）
  document.getElementById('splash-static')?.remove()
})

function onSplashDone() {
  showSplash.value = false
  localStorage.setItem('shihui_splash_seen', '1')
}

function onLogout() {
  store.logout()
  window.location.hash = '#/login'
}
</script>

<style scoped>
.app-shell { min-height: 100vh; }

/* 顶栏：白底 + 底部 1px 分隔线，内容对齐 1120px 上限 */
.topbar {
  position: sticky; top: 0; z-index: 20;
  background: var(--st-white);
  border-bottom: 1px solid var(--st-border);
}
.topbar-inner {
  max-width: 1120px;
  margin: 0 auto;
  display: flex; justify-content: space-between; align-items: center;
  padding: 12px 24px;
}
.brand { display: flex; align-items: center; gap: 10px; cursor: pointer; }
.brand-logo {
  width: 28px; height: 28px;
  border-radius: 8px;
  background: var(--st-purple);
  color: #fff;
  font-size: 15px; font-weight: 700;
  display: inline-flex; align-items: center; justify-content: center;
  box-shadow: inset 0 1px 0 rgba(255, 255, 255, 0.2), 0 2px 8px rgba(22, 119, 255, 0.4);
}
.brand-word {
  font-size: 18px; font-weight: 700; letter-spacing: -0.02em;
  color: var(--st-navy);
}
.brand-sub {
  font-size: 12px; color: var(--st-muted);
  padding-left: 10px;
  border-left: 1px solid var(--st-border);
}
.topbar-right { display: flex; align-items: center; gap: 8px; }
.who { font-size: 13px; color: var(--st-ink); font-weight: 500; }

/* 底部导航：悬浮白卡 12px 圆角 + 双层阴影，选中项蓝字浅蓝底 */
.tabbar {
  position: fixed; bottom: 16px; left: 50%;
  transform: translateX(-50%);
  width: min(560px, calc(100% - 32px));
  z-index: 20;
  display: flex; gap: 4px;
  background: var(--st-white);
  border-radius: 12px;
  box-shadow: var(--st-shadow-card-hover);
  padding: 6px;
}
.tab {
  flex: 1;
  text-align: center;
  padding: 9px 0;
  cursor: pointer;
  border-radius: 8px;
  transition: background 300ms ease-out, color 300ms ease-out;
}
.tab-text { color: var(--st-ink); font-size: 14px; font-weight: 500; transition: color 300ms ease-out; }
.tab:hover { background: var(--st-canvas); }
.tab.on { background: var(--st-purple-10); }
.tab.on .tab-text { color: var(--st-purple); font-weight: 600; }
</style>
