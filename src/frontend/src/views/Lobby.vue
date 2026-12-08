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
          <button class="btn" :class="room.joined ? 'primary' : ''" :disabled="room.status === 'finished'" @click="enter(room)">
            {{ room.joined ? '进入房间' : '加入房间' }}
          </button>
        </footer>
      </article>

      <p v-if="!rooms.length && !loading" class="panel empty">还没有房间，等待管理员开启第一桩案件……</p>
    </div>

    <div v-if="isAdmin" class="panel create">
      <h3>管理员 · 创建新案件</h3>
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
