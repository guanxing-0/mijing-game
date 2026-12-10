<script setup>
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'

import api, { errText } from '../api'
import { refreshMe, store } from '../store'

const router = useRouter()

const rooms = ref([])
const loading = ref(false)
const error = ref('')
const notice = ref('')

const isAdmin = computed(() => store.user?.role === 'admin')
const form = ref({ name: '', background: '', suspectsText: '', true_culprit: '' })
const creating = ref(false)
const difficulty = ref('normal')
const generating = ref(false)
const closedRooms = ref([])
const showClosed = ref(false)
const loadingClosed = ref(false)

const parsedSuspects = computed(() =>
  form.value.suspectsText
    .split('\n')
    .map((line) => line.trim())
    .filter(Boolean)
    .map((line) => {
      const [name, ...rest] = line.split('|')
      return { name: (name || '').trim(), persona: rest.join('|').trim() }
    })
    .filter((item) => item.name),
)

const parsedNames = computed(() => parsedSuspects.value.map((item) => item.name))

const statusLabel = (status) =>
  ({ waiting: '等待玩家', playing: '进行中', finished: '已结束' }[status] || status)

async function loadRooms() {
  loading.value = true
  try {
    const { data } = await api.get('/rooms')
    rooms.value = data
  } catch (err) {
    error.value = errText(err)
  } finally {
    loading.value = false
  }
}

async function loadClosedRooms() {
  loadingClosed.value = true
  try {
    const { data } = await api.get('/rooms/closed')
    closedRooms.value = data
  } catch (err) {
    error.value = errText(err)
  } finally {
    loadingClosed.value = false
  }
}

async function toggleClosed() {
  showClosed.value = !showClosed.value
  if (showClosed.value) await loadClosedRooms()
}

async function closeRoom(room) {
  if (!window.confirm(`确定强制关闭案件「${room.name}」吗？关闭后将不再显示在大厅。`)) return
  error.value = ''
  notice.value = ''
  try {
    await api.delete(`/rooms/${room.id}`)
    notice.value = `案件「${room.name}」已强制关闭`
    await loadRooms()
    if (showClosed.value) await loadClosedRooms()
  } catch (err) {
    error.value = errText(err)
  }
}

async function enter(room) {
  error.value = ''
  try {
    if (!room.joined) {
      await api.post(`/rooms/${room.id}/join`)
    }
    router.push(`/room/${room.id}`)
  } catch (err) {
    error.value = errText(err)
  }
}

async function generateScript() {
  if (generating.value) return
  error.value = ''
  notice.value = ''
  generating.value = true
  try {
    // 生成耗时较长，单独放宽超时
    const { data } = await api.post(
      '/rooms/generate',
      { difficulty: difficulty.value },
      { timeout: 120000 },
    )
    form.value.name = data.name
    form.value.background = data.background
    form.value.suspectsText = (data.suspects || []).join('\n')
    form.value.true_culprit = data.true_culprit
    notice.value = '剧本已生成，请确认内容后点击“创建案件”'
  } catch (err) {
    error.value = errText(err)
  } finally {
    generating.value = false
  }
}

async function createRoom() {
  if (creating.value) return
  error.value = ''
  notice.value = ''

  const suspects = parsedSuspects.value
  if (!form.value.name.trim()) {
    error.value = '请填写案件名称'
    return
  }
  if (form.value.background.trim().length < 10) {
    error.value = '剧本背景至少 10 个字'
    return
  }
  if (suspects.length < 2) {
    error.value = '至少需要 2 名嫌疑人（每行一位，格式：姓名|人设）'
    return
  }
  if (!parsedNames.value.includes(form.value.true_culprit)) {
    error.value = '请选择真实凶手'
    return
  }

  creating.value = true
  try {
    await api.post('/rooms', {
      name: form.value.name.trim(),
      background: form.value.background.trim(),
      suspects,
      true_culprit: form.value.true_culprit,
    })
    form.value = { name: '', background: '', suspectsText: '', true_culprit: '' }
    notice.value = '案件已创建，真凶身份仅保存在服务端'
    await loadRooms()
  } catch (err) {
    error.value = errText(err)
  } finally {
    creating.value = false
  }
}

onMounted(async () => {
  try {
    await refreshMe()
  } catch {
    /* token 失效由拦截器处理 */
  }
  await loadRooms()
})
</script>

<template>
  <div class="lobby">
    <div class="lobby-head">
      <h2>谜境大厅</h2>
      <p>选择一桩悬案，进入动态生成的推理现场。</p>
    </div>

    <div class="grid">
      <article v-for="room in rooms" :key="room.id" class="panel room-card">
        <header>
          <h3>{{ room.name }}</h3>
          <span class="pill" :class="room.status">{{ statusLabel(room.status) }}</span>
        </header>
        <p class="desc">{{ room.background }}</p>
        <footer>
          <span class="meta">{{ room.suspects.length }} 名嫌疑人 · {{ room.player_count }} 人参与</span>
          <div class="room-actions">
            <button class="btn" :class="room.joined ? 'primary' : ''" :disabled="room.status === 'finished'" @click="enter(room)">
              {{ room.joined ? '进入房间' : '加入房间' }}
            </button>
            <button v-if="isAdmin" class="btn danger small" @click="closeRoom(room)">🔒 强制关闭</button>
          </div>
        </footer>
      </article>

      <p v-if="!rooms.length && !loading" class="panel empty">还没有房间，等待管理员开启第一桩案件……</p>
    </div>

    <div v-if="isAdmin" class="panel closed">
      <div class="closed-head">
        <h3>历史案件 · 已关闭</h3>
        <button class="btn ghost small" @click="toggleClosed">
          {{ showClosed ? '收起' : '查看历史案件' }}
        </button>
      </div>
      <div v-if="showClosed">
        <p v-if="loadingClosed" class="hint">加载中…</p>
        <p v-else-if="!closedRooms.length" class="empty">暂无已关闭的房间</p>
        <ul v-else class="closed-list">
          <li v-for="room in closedRooms" :key="room.id">
            <div class="closed-info">
              <strong>{{ room.name }}</strong>
              <span class="meta">{{ room.suspects.length }} 名嫌疑人 · {{ room.player_count }} 人参与</span>
            </div>
            <button class="btn small" @click="router.push(`/room/${room.id}`)">查看</button>
          </li>
        </ul>
      </div>
    </div>

    <div v-if="isAdmin" class="panel create">
      <h3>管理员 · 创建新案件</h3>
      <div class="form-row">
        <label>
          剧本难度
          <select v-model="difficulty">
            <option value="easy">简单（3 名嫌疑人）</option>
            <option value="normal">普通（5 名嫌疑人）</option>
            <option value="hard">困难（6-7 名嫌疑人）</option>
          </select>
        </label>
        <button class="btn" :disabled="generating" @click="generateScript">
          {{ generating ? '生成中…' : '🎲 一键生成剧本' }}
        </button>
      </div>
      <div class="form-row">
        <label>
          案件名称
          <input v-model="form.name" placeholder="如：雾港钟楼的最后一夜" />
        </label>
        <label>
          剧本背景
          <textarea v-model="form.background" rows="4" placeholder="描述案发场景、时间与已知线索……"></textarea>
        </label>
        <label>
          嫌疑人（每行一位，格式：姓名|人设）
          <textarea
            v-model="form.suspectsText"
            rows="4"
            placeholder="沈墨|沉默寡言的钟表匠&#10;白露|值夜班的护士"
          ></textarea>
        </label>
        <label>
          真实凶手（仅后端可见，不会下发给前端）
          <select v-model="form.true_culprit">
            <option value="" disabled>请选择</option>
            <option v-for="name in parsedNames" :key="name" :value="name">{{ name }}</option>
          </select>
        </label>
        <button class="btn primary" :disabled="creating" @click="createRoom">
          {{ creating ? '创建中…' : '创建案件' }}
        </button>
        <p v-if="error" class="error">{{ error }}</p>
        <p v-else-if="notice" class="notice">{{ notice }}</p>
      </div>
    </div>
  </div>
</template>
