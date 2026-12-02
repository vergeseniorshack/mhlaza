<template>
  <div>
    <div class="row gap-12 mb-12" style="flex-wrap: wrap;">
      <el-radio-group v-model="game">
        <el-radio-button value="ssq">双色球</el-radio-button>
        <el-radio-button value="dlt">大乐透</el-radio-button>
      </el-radio-group>
      <div class="grow"></div>
      <el-button type="primary" :loading="loading" @click="generate">生成五注</el-button>
    </div>

    <div v-if="result" class="result">
      <div class="panel mb-12" style="border-color: var(--line-strong);">
        <div class="panel-title">
          <span class="eyebrow">下一期参考 · {{ GAMES[game].name }}</span>
          <span class="grow"></span>
          <span class="faint" style="font-size:12px;">生成时间 {{ result.generated_at }}</span>
        </div>
        <div class="notes">
          <div v-for="(note, i) in result.notes" :key="i" class="note">
            <div class="note-head">
              <span class="note-idx num">{{ String(i + 1).padStart(2, '0') }}</span>
              <span class="note-mode">{{ modeLabel(note.mode) }}</span>
            </div>
            <div class="row gap-8">
              <BallNumber v-for="n in note.front" :key="n" :n="n" :game="game" zone="front" />
              <BallNumber v-for="n in note.back" :key="'b'+n" :n="n" :game="game" zone="back" />
            </div>
          </div>
        </div>
        <div class="disclaimer mt-12 faint" style="font-size:12px;">
          {{ result.note }} · 算法：{{ result.algorithm }}
        </div>
      </div>
    </div>

    <div v-else class="panel empty">
      <div class="empty-ball duo"><span class="eminiball ssq-front"></span><span class="eminiball dlt-back"></span></div>
      <div class="muted">尚未生成号码。选择玩法后点击「生成五注」。</div>
    </div>

    <div class="panel" v-if="history.length">
      <div class="panel-title"><span class="eyebrow">历史推荐</span></div>
      <div v-for="h in history" :key="h.id" class="hist-row">
        <div class="faint num" style="font-size:12px; width: 130px;">{{ h.generated_at?.slice(0, 16) }}</div>
        <div class="row gap-6 grow" style="flex-wrap: wrap;">
          <BallNumber v-for="(n, j) in h.numbers[0].front" :key="'f'+j" :n="n" :game="h.game_type" zone="front" size="22" />
          <BallNumber v-for="(n, j) in h.numbers[0].back" :key="'b'+j" :n="n" :game="h.game_type" zone="back" size="22" />
        </div>
        <span class="faint" style="font-size:12px;">{{ GAMES[h.game_type].name }}</span>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { api, toastError } from '../api/client'
import { GAMES } from '../gameMeta'
import BallNumber from '../components/BallNumber.vue'

const game = ref('ssq')
const loading = ref(false)
const result = ref(null)
const history = ref([])

const MODE_LABEL = { hot: '热号', cold: '冷号', balanced: '均衡', random: '随机' }
function modeLabel(m) { return MODE_LABEL[m] || m }

async function generate() {
  loading.value = true
  try {
    result.value = await api.recommend(game.value, 5)
    await loadHistory()
  } catch (e) { toastError(e) }
  finally { loading.value = false }
}

async function loadHistory() {
  try { history.value = await api.recommendHistory(game.value, 6) } catch (e) { /* 忽略 */ }
}

watch(game, loadHistory)
onMounted(loadHistory)
</script>

<style scoped>
.result { animation: rise 0.3s ease; }
@keyframes rise { from { opacity: 0; transform: translateY(8px); } to { opacity: 1; transform: none; } }
.notes { display: grid; grid-template-columns: repeat(auto-fill, minmax(280px, 1fr)); gap: 12px; }
.note { border: 1px solid var(--line); border-radius: var(--radius); padding: 14px; background: var(--bg-soft); }
.note-head { display: flex; align-items: center; justify-content: space-between; margin-bottom: 12px; }
.note-idx { font-size: 13px; color: var(--ink-faint); font-weight: 700; }
.note-mode { font-size: 11px; color: var(--ink-faint); }
.disclaimer { padding-top: 12px; border-top: 1px dashed var(--line); }
.empty { text-align: center; padding: 60px; }
.empty-ball { display: flex; justify-content: center; margin-bottom: 14px; }
.eminiball { width: 40px; height: 40px; border-radius: 50%; }
.eminiball.ssq-front { background: radial-gradient(circle at 32% 28%, #fff5, transparent 35%), radial-gradient(circle at 50% 55%, #ff8a8e, #e5484d 60%, #9d1f28); }
.eminiball.dlt-back { background: radial-gradient(circle at 50% 55%, #4fd6c4, #14b8a6 60%, #0a6f63); margin-left: -8px; }
.hist-row { display: flex; align-items: center; gap: 12px; padding: 10px 0; border-bottom: 1px solid var(--line); }
.hist-row:last-child { border-bottom: none; }
</style>