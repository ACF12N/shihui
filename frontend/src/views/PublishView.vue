<template>
  <div class="page">
    <h1 class="st-heading page-title">发布启事</h1>

    <el-alert type="info" :closable="false" style="margin:16px 0 20px"
      title="第一步：拍一张照片，AI 自动识别类别与颜色（识别失败可手动填写）" />

    <div class="st-card publish-card">
      <div class="photo-row">
        <img v-if="preview" :src="preview" class="preview" alt="预览" />
        <div class="photo-actions">
          <input ref="fileInput" type="file" accept="image/jpeg,image/png,image/webp" style="display:none" @change="onPick" />
          <el-button type="primary" :loading="detecting" @click="triggerPick">
            {{ detecting ? 'AI 识别中…' : '拍照 / 选图' }}
          </el-button>
          <!-- AI 识别结果：navy 代码块，等宽字体，做 API 感 -->
          <div v-if="detectResult" class="code-block detect-result">
            <span class="code-head">POST /api/v1/items/detect · <span class="ok">200</span></span>
            <pre>{{ detectJson }}</pre>
          </div>
          <span v-else-if="detectFailed" class="muted">AI 未识别到常见物品，请手动填写（自动回退）</span>
          <span v-else class="muted">识别成功后自动填入类别与颜色，置信度以小数展示</span>
        </div>
      </div>

      <el-form label-position="top" style="margin-top:8px">
        <el-form-item label="类型">
          <el-radio-group v-model="form.type">
            <el-radio-button value="found">我捡到了（拾物）</el-radio-button>
            <el-radio-button value="lost">我丢了（寻物）</el-radio-button>
          </el-radio-group>
        </el-form-item>
        <el-form-item label="类别">
          <el-select v-model="form.category" allow-create filterable clearable default-first-option
            placeholder="选择类别，或直接输入新类别（回车确认）">
            <el-option v-for="c in categoryOptions" :key="c" :label="c" :value="c" />
          </el-select>
          <div class="muted" style="margin-top:4px">没有想要的类别？直接输入即可，如「吉他」「羽毛球拍」</div>
        </el-form-item>
        <div class="grid2">
          <el-form-item label="颜色"><el-input v-model="form.color" /></el-form-item>
          <el-form-item label="品牌"><el-input v-model="form.brand" /></el-form-item>
        </div>
        <el-form-item label="地点"><el-input v-model="form.location" placeholder="如：图书馆三楼" /></el-form-item>
        <el-form-item label="发生时间">
          <el-date-picker v-model="form.occurred_at" type="datetime" style="width:100%" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input v-model="form.description" type="textarea" :rows="3"
            placeholder="补充细节（如：包上有一个小狗挂饰）——描述越细，匹配越准" />
        </el-form-item>
        <el-button type="primary" style="width:100%" :loading="submitting" @click="submit">发布</el-button>
      </el-form>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import { ElMessage } from 'element-plus'
import api from '../api'

const fileInput = ref(null)
const preview = ref('')
const detecting = ref(false)
const detectResult = ref(null)
const detectFailed = ref(false)
const submitting = ref(false)
let file = null

const detectJson = computed(() =>
  detectResult.value
    ? JSON.stringify(detectResult.value, null, 2)
    : ''
)

// 预置常见类别 + 库里已出现的自定义类别（动态合并，自定义类别排前面）
const PRESET_CATEGORIES = ['双肩包', '手提包', '雨伞', '校园卡', '水杯', '水瓶', '耳机', '笔记本电脑', '手机', '书本', '剪刀', '钟表', '行李箱', '运动球类', '网球拍', '滑板', '飞盘', '风筝', '鼠标', '键盘', '毛绒玩偶']
const categoryOptions = ref([...PRESET_CATEGORIES])

onMounted(async () => {
  try {
    const { data } = await api.categories()
    const dynamic = (data.categories || []).filter((c) => !PRESET_CATEGORIES.includes(c))
    categoryOptions.value = [...dynamic, ...PRESET_CATEGORIES]
  } catch { /* 拉不到动态类别时退回预置列表 */ }
})

const form = reactive({
  type: 'found', category: '', brand: '', color: '',
  location: '', occurred_at: new Date(), description: '',
})

// 模板 ref：script setup 下 fileInput.value 即 input 元素（Vue3 字符串 ref 绑定到 setup 同名 ref）
function triggerPick() {
  fileInput.value?.click()
}

async function onPick(e) {
  file = e.target.files?.[0]
  if (!file) return
  preview.value = URL.createObjectURL(file)
  detectResult.value = null
  detectFailed.value = false
  detecting.value = true
  try {
    const fd = new FormData()
    fd.append('image', file)
    const { data } = await api.detect(fd)
    if (data) {
      detectResult.value = data
      form.category = data.category
      form.color = data.color
    } else {
      detectFailed.value = true
    }
  } finally {
    detecting.value = false
  }
}

async function submit() {
  if (!form.category) return ElMessage.warning('请填写类别')
  if (!form.location) return ElMessage.warning('请填写地点')
  submitting.value = true
  try {
    const fd = new FormData()
    fd.append('type', form.type)
    fd.append('category', form.category)
    fd.append('brand', form.brand || '')
    fd.append('color', form.color || '')
    fd.append('description', form.description || '')
    fd.append('location', form.location)
    fd.append('occurred_at', new Date(form.occurred_at).toISOString().slice(0, 16))
    if (file) fd.append('image', file)
    await api.publish(fd)
    ElMessage.success('发布成功，已触发智能匹配')
    window.location.hash = '#/home'
  } catch (err) {
    // 失败详情由 axios 拦截器统一弹出；这里只保持页面可重试
  } finally {
    submitting.value = false
  }
}
</script>

<style scoped>
.page-title { margin: 24px 0 4px; }

.publish-card { margin-top: 0; }

.photo-row { display: flex; gap: 16px; align-items: flex-start; margin-bottom: 20px; padding-bottom: 20px; border-bottom: 1px solid var(--st-border); }
.photo-actions { display: flex; flex-direction: column; gap: 12px; align-items: flex-start; }
.photo-actions .muted { line-height: 1.5; }
.detect-result { max-width: 340px; }

.preview {
  width: 132px; height: 132px; object-fit: cover;
  border-radius: 8px;
  border: 1px solid var(--st-border);
  background: var(--st-canvas);
}

.grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 0 16px; }
</style>
