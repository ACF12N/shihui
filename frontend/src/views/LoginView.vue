<template>
  <div class="login-page">
    <!-- 首屏 hero：40px 蓝网格，向下渐隐 -->
    <section class="hero grid-hero">
      <h1 class="st-display hero-title">拾回</h1>
      <p class="hero-sub">校园失物<span class="st-gradient-text">智能协寻</span>平台</p>
      <p class="hero-line">AI 识别 · 语义匹配 · 信用问答，让失物更快回家</p>
    </section>

    <div class="login-card st-card">
      <el-tabs v-model="tab">
        <el-tab-pane label="登录" name="login">
          <el-form label-position="top">
            <el-form-item label="账号"><el-input v-model="form.username" placeholder="虚构学号 / 用户名" /></el-form-item>
            <el-form-item label="密码"><el-input v-model="form.password" type="password" show-password placeholder="请输入密码" /></el-form-item>
            <el-button type="primary" style="width:100%" :loading="loading" @click="doLogin">登录</el-button>
          </el-form>
        </el-tab-pane>

        <el-tab-pane label="注册（学生）" name="register">
          <el-form label-position="top">
            <el-form-item label="账号"><el-input v-model="reg.username" placeholder="自建账号体系，无需手机号" /></el-form-item>
            <el-form-item label="昵称"><el-input v-model="reg.nickname" placeholder="如：同学甲" /></el-form-item>
            <el-form-item label="密码"><el-input v-model="reg.password" type="password" show-password placeholder="请设置密码" /></el-form-item>
            <el-button type="primary" style="width:100%" :loading="loading" @click="doRegister">注册并登录</el-button>
          </el-form>
        </el-tab-pane>
      </el-tabs>
    </div>
  </div>
</template>

<style scoped>
/* 登录页：hero 网格底纹 + 白卡表单 */
.login-page {
  max-width: 1120px;
  margin: 0 auto;
  padding: 0 24px 64px;
}
.hero {
  padding: 72px 0 56px;
  margin-bottom: 32px;
  text-align: center;
}
.hero-title { font-size: clamp(48px, 8vw, 64px); }
.hero-sub {
  font-family: var(--st-font-ui);
  font-size: 22px;
  font-weight: 600;
  letter-spacing: -0.01em;
  color: var(--st-navy);
  margin: 16px 0 8px;
}
.hero-line {
  font-size: 14px;
  color: var(--st-muted);
  margin: 0;
}

/* 表单卡：白卡 12px + 两段阴影，窄内容区 */
.login-card {
  max-width: 420px;
  margin: 0 auto;
  padding: 8px 24px 24px;
}
</style>

<script setup>
import { reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../api'
import { useUserStore } from '../stores/user'

const store = useUserStore()
const tab = ref('login')
const loading = ref(false)
const form = reactive({ username: '', password: '' })
const reg = reactive({ username: '', nickname: '', password: '' })

async function doLogin() {
  loading.value = true
  try {
    const { data } = await api.login(form)
    store.setSession(data.access_token, {
      id: data.user_id, role: data.role, username: form.username, nickname: form.username,
    })
    ElMessage.success('登录成功')
    window.location.hash = '#/home'
  } finally { loading.value = false }
}

async function doRegister() {
  loading.value = true
  try {
    await api.register(reg)
    const { data } = await api.login({ username: reg.username, password: reg.password })
    store.setSession(data.access_token, {
      id: data.user_id, role: data.role, username: reg.username, nickname: reg.nickname || reg.username,
    })
    ElMessage.success('注册成功')
    window.location.hash = '#/home'
  } finally { loading.value = false }
}
</script>
