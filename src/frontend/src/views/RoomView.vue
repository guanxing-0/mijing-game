<script setup>
import { computed, nextTick, onMounted, onUnmounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'

import api, { errText } from '../api'
import { refreshMe, store } from '../store'

const route = useRoute()
const router = useRouter()
const roomId = Number(route.params.id)

const room = ref(null)
const messages = ref([])
const accusations = ref([])
const input = ref('')
const sending = ref(false)
const error = ref('')
const notice = ref('')
const accusing = ref('')
const hintLoading = ref(false)
const chatEl = ref(null)
let timer = null

const isAdmin = computed(() => store.user?.role === 'admin')
const suspects = computed(() => room.value?.suspects || [])
const finished = computed(() => room.value?.status === 'finished')
const canChat = computed(() => room.value?.status === 'playing' && room.value?.joined)
const hintRemaining = computed(() => room.value?.hint_remaining ?? 2)
const statusText = computed(
  () => ({ waiting: '等待玩家', playing: '推理进行中', finished: '本局已结束' }[room.value?.status] || ''),
)

function scrollBottom() {
  nextTick(() => {
    if (chatEl.value) chatEl.value.scrollTop = chatEl.value.scrollHeight
  })
}

function time(value) {
  if (!value) return ''
  return new Date(value).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })
}

async function loadRoom() {
  const { data } = await api.get(`/rooms/${roomId}`)
  if (!data.joined && data.status !== 'finished') {
    const res = await api.post(`/rooms/${roomId}/join`)
    room.value = res.data
  } else {
    room.value = data
  }
}

async function loadMessages() {
  try {
    const { data } = await api.get(`/rooms/${roomId}/messages`)
    const old = messages.value
    const changed =
      data.length !== old.length ||
      data.some((item, index) => item.id !== old[index]?.id)
    if (changed) {
      messages.value = data
      scrollBottom()
    }
  } catch {
    /* 轮询失败时静默 */
  }
}

async function loadAccusations() {
  if (!isAdmin.value) return
  try {
    const { data } = await api.get(`/rooms/${roomId}/accusations`)
    accusations.value = data
  } catch {
    /* 忽略 */
  }
}

async function send() {
  const content = input.value.trim()
  if (!content || sending.value) return
  sending.value = true
  error.value = ''
  notice.value = ''
  try {
    await api.post(`/chat/${roomId}`, { content })
    input.value = ''
    await loadMessages()
  } catch (err) {
    error.value = errText(err)
  } finally {
    sending.value = false
  }
}

async function accuse(target) {
  if (accusing.value || !canChat.value || room.value?.accused) return
  if (!window.confirm(`确定指认「${target}」为真凶吗？每位玩家只有一次机会。`)) return

  accusing.value = target
  error.value = ''
  notice.value = ''
  try {
    const { data } = await api.post(`/accusations/${roomId}`, { target })
    notice.value = data.message
    await refreshMe()
    await loadRoom()
    await loadMessages()
    await loadAccusations()
  } catch (err) {
    error.value = errText(err)
  } finally {
    accusing.value = ''
  }
}

async function askHint() {
  if (hintLoading.value || !canChat.value || hintRemaining.value <= 0) return

  hintLoading.value = true
  error.value = ''
  notice.value = ''
  try {
    const { data } = await api.post(`/chat/${roomId}/hint`)
    if (room.value) room.value.hint_remaining = data.hint_remaining
    notice.value = `侦探直觉已使用，本局剩余 ${data.hint_remaining} 次`
    await loadMessages()
  } catch (err) {
    error.value = errText(err)
    await loadRoom().catch(() => {
      /* 同步最新剩余次数 */
    })
  } finally {
    hintLoading.value = false
  }
}

onMounted(async () => {
  try {
    await loadRoom()
    await loadMessages()
    await loadAccusations()
    timer = setInterval(() => {
      loadRoom().catch(() => {
        /* 轮询失败时静默 */
      })
      loadMessages()
      loadAccusations()
    }, 4000)
  } catch (err) {
    error.value = errText(err)
  }
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})
</script>

<template>
  <div class="room">
    <aside class="room-side">
      <div class="panel">
        <h3>{{ room?.name || '加载中…' }}</h3>
        <span v-if="room" class="pill" :class="room.status">{{ statusText }}</span>
        <p class="background">{{ room?.background }}</p>
        <button class="btn ghost small" style="margin-top: 12px" @click="router.push('/lobby')">← 返回大厅</button>
      </div>

      <div class="panel">
        <h4>嫌疑人</h4>
        <ul class="suspects">
          <li v-for="suspect in suspects" :key="suspect.name">
            <div class="suspect-info">
              <strong>{{ suspect.name }}</strong>
              <span>{{ suspect.persona || '身份不详' }}</span>
            </div>
            <button
              class="btn danger small"
              :disabled="!canChat || room?.accused || accusing === suspect.name"
              @click="accuse(suspect.name)"
            >
              {{ room?.accused ? '已指认' : '指认' }}
            </button>
          </li>
        </ul>
        <p class="hint">每位玩家每局仅可指认一次：正确 +10 分，错误 -5 分。</p>
      </div>

      <div v-if="isAdmin" class="panel">
        <h4>指认记录（管理员）</h4>
        <ul class="records">
          <li v-for="record in accusations" :key="record.id">
            <span>{{ record.username }}</span>
            <span>→ {{ record.target }}</span>
            <span :class="record.is_correct ? 'ok' : 'bad'">{{ record.is_correct ? '正确' : '错误' }}</span>
          </li>
          <li v-if="!accusations.length" class="empty">暂无指认</li>
        </ul>
      </div>
    </aside>

    <section class="panel chat">
      <div ref="chatEl" class="chat-scroll">
        <div v-if="!messages.length" class="chat-empty">夜色沉沉，谜境的帷幕已经拉开……</div>
        <div v-for="message in messages" :key="message.id" class="msg" :class="message.role">
          <div class="msg-head">
            <span class="msg-name">
              {{ message.role === 'ai' ? '主持人' : message.role === 'system' ? '系统' : message.username || '玩家' }}
            </span>
            <span class="msg-time">{{ time(message.created_at) }}</span>
          </div>
          <div class="msg-body">{{ message.content }}</div>
        </div>
      </div>

      <div class="chat-bar">
        <button
          class="btn ghost small"
          :disabled="!canChat || hintRemaining <= 0 || hintLoading"
          @click="askHint"
        >
          💡 侦探直觉（剩余{{ hintRemaining }}次）
        </button>
        <input
          v-model="input"
          :disabled="!canChat || sending"
          :placeholder="canChat ? '描述你的动作或推理……' : '当前无法发言'"
          @keyup.enter="send"
        />
        <button class="btn primary" :disabled="!canChat || sending || !input.trim()" @click="send">
          {{ sending ? '推理中…' : '发送' }}
        </button>
      </div>

      <p v-if="error" class="error">{{ error }}</p>
      <p v-else-if="notice" class="notice">{{ notice }}</p>
      <p v-else-if="finished" class="notice">本局已结束，真相已封存。</p>
    </section>
  </div>
</template>
