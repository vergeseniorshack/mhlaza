<template>
  <div class="game-layout">
    <!-- 左：存档 -->
    <div class="panel saves">
      <div class="panel-title">
        <span class="eyebrow">存档</span>
        <span class="grow"></span>
        <el-button size="small" type="primary" @click="dialog = true">新建</el-button>
      </div>
      <div v-if="!saves.length" class="muted" style="text-align:center; padding: 24px 0;">暂无存档。点击「新建」开始一局。</div>
      <div v-for="s in saves" :key="s.id" class="save-item" :class="{ active: currentId === s.id }" @click="select(s.id)">
        <div class="row gap-8">
          <span class="dot" :style="{ background: s.status === 'active' ? 'var(--ok)' : 'var(--ink-faint)' }"></span>
          <div class="grow">
            <div class="save-name">{{ s.name }}</div>
            <div class="faint" style="font-size:11px;">{{ MODE_LABEL[s.game_mode] }} · {{ s.status === 'active' ? '进行中' : '已结束' }}</div>
          </div>
          <el-button text size="small" @click.stop="remove(s.id)">删除</el-button>
        </div>
        <div class="num save-bal">{{ Math.round(s.balance) }} 元</div>
      </div>
      <div class="faint mt-12" style="font-size:11px; line-height:1.6;">
        双色球：周二/四/日 21:15 · 大乐透：周一/三/六 21:25<br />
        游戏按真实开奖日期逐期推进，一期买一次。
      </div>
    </div>

    <!-- 右：对局 -->
    <div class="grow">
      <div v-if="!currentId" class="panel empty">请新建或选择一个存档开始。</div>

      <template v-else-if="state">
        <!-- 顶栏：余额 + 进度 -->
        <div class="panel mb-12">
          <div class="row gap-16" style="flex-wrap: wrap; align-items: center;">
            <div>
              <div class="faint" style="font-size:12px;">当前余额</div>
              <div class="balance num" :style="{ color: state.balance >= 0 ? 'var(--ok)' : 'var(--danger)' }">{{ Math.round(state.balance) }}</div>
            </div>
            <div class="grow"></div>
            <div class="progress-info faint" style="font-size:13px; text-align:right;">
              第 <span class="num" style="color:var(--ink);">{{ state.next_index }}</span> / {{ state.total_draws }} 期
              <span v-if="state.status === 'finished'" style="color:var(--danger); margin-left:8px;">已结束</span>
            </div>
          </div>
        </div>

        <!-- 已结束 -->
        <div v-if="state.status === 'finished'" class="panel finished">
          <div class="faint">对局结束。累计投入 {{ logSum.cost }} 元，累计中奖 {{ logSum.win }} 元。</div>
        </div>

        <!-- 进行中 -->
        <template v-else>
          <!-- 下一期 -->
          <div class="panel mb-12">
            <div class="panel-title">
              <span class="eyebrow">下一期</span>
              <span class="grow"></span>
              <span class="faint" style="font-size:12px;">{{ GAMES[nextGame].name }} · 每注 2 元</span>
            </div>
            <div class="row gap-16" style="flex-wrap: wrap; align-items: center;">
              <div class="next-date num" style="font-size:20px;">{{ state.next_draw.date }} <span class="faint" style="font-size:13px;">{{ state.next_draw.issue }} 期</span></div>
              <div class="next-type" :style="{ color: nextColor }">● {{ GAMES[nextGame].name }}</div>
            </div>

            <!-- 选号 -->
            <div class="mt-16" v-if="!state.pending_bet">
              <div class="fname">{{ nextMeta.front.label }}（≥{{ nextMeta.front.count }} 个即复式）· 已选 {{ front.length }}</div>
              <NumberGrid v-model="front" :min="nextMeta.front.min" :max="nextMeta.front.max" :color="nextMeta.front.color" />
              <div class="fname mt-12">{{ nextMeta.back.label }}（≥{{ nextMeta.back.count }} 个即复式）· 已选 {{ back.length }}</div>
              <NumberGrid v-model="back" :min="nextMeta.back.min" :max="nextMeta.back.max" :color="nextMeta.back.color" />
              <div class="row gap-12 mt-16" style="align-items: center;">
                <div class="row gap-8 grow">
                  <BallNumber v-for="n in front" :key="'f'+n" :n="n" :game="nextGame" zone="front" :size="28" />
                  <BallNumber v-for="n in back" :key="'b'+n" :n="n" :game="nextGame" zone="back" :size="28" />
                </div>
                <div class="faint num" style="font-size:13px;">{{ cost === 0 ? '—' : cost + ' 注 · ' + cost * 2 + ' 元' }}</div>
                <el-button type="primary" :disabled="!canBet" @click="placeBet">确认投注</el-button>
              </div>
            </div>

            <!-- 已投注，待开奖 -->
            <div v-else class="pending row gap-12" style="align-items:center;">
              <div class="row gap-8">
                <BallNumber v-for="n in state.pending_bet.ticket.front" :key="'f'+n" :n="n" :game="state.pending_bet.game_type" zone="front" :size="30" />
                <BallNumber v-for="n in state.pending_bet.ticket.back" :key="'b'+n" :n="n" :game="state.pending_bet.game_type" zone="back" :size="30" />
              </div>
              <div class="grow faint num">成本 {{ state.pending_bet.cost }} 元</div>
              <el-button type="warning" @click="reveal">开奖</el-button>
            </div>
          </div>
        </template>

        <!-- 开奖结果 -->
        <div v-if="lastReveal" class="panel reveal">
          <div class="panel-title"><span class="eyebrow">开奖结果 · {{ lastReveal.draw.issue }}</span></div>
          <div class="row gap-12" style="flex-wrap: wrap; align-items:center;">
            <div class="row gap-8">
              <BallNumber v-for="n in lastReveal.draw.front" :key="'f'+n" :n="n" :game="lastReveal.draw.game_type" zone="front" :size="34" />
              <BallNumber v-for="n in lastReveal.draw.back" :key="'b'+n" :n="n" :game="lastReveal.draw.game_type" zone="back" :size="34" />
            </div>
            <div class="grow"></div>
            <div class="result-box">
              <div class="faint" style="font-size:12px;">命中 {{ lastReveal.matched.front_hits }} + {{ lastReveal.matched.back_hits }} · {{ lastReveal.tier_name || '未中奖' }}</div>
              <div class="num" style="font-size:20px; color: var(--gold); margin-top:4px;">+{{ lastReveal.winnings }} 元</div>
            </div>
          </div>
        </div>

        <!-- 日志 -->
        <div class="panel mt-12">
          <div class="panel-title"><span class="eyebrow">投注记录</span></div>
          <el-table :data="logsReversed" size="small" max-height="360" style="width:100%;">
            <el-table-column prop="reveal_issue" label="期号" width="90" />
            <el-table-column prop="reveal_date" label="日期" width="100" />
            <el-table-column label="玩法" width="80">
              <template #default="{ row }"><span class="faint">{{ GAMES[row.game_type].name }}</span></template>
            </el-table-column>
            <el-table-column label="投注号码">
              <template #default="{ row }">
                <span class="row gap-6">
                  <BallNumber v-for="n in row.ticket.front" :key="n" :n="n" :game="row.game_type" zone="front" :size="20" />
                  <BallNumber v-for="n in row.ticket.back" :key="'b'+n" :n="n" :game="row.game_type" zone="back" :size="20" />
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="cost" label="成本" width="80"><template #default="{ row }"><span class="num">{{ row.cost }}</span></template></el-table-column>
            <el-table-column label="结果" width="120">
              <template #default="{ row }">
                <span class="num" :style="{ color: row.winnings > 0 ? 'var(--gold)' : 'var(--ink-faint)' }">
                  {{ row.winnings > 0 ? '+' + row.winnings : '未中奖' }}
                </span>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </template>
    </div>

    <!-- 新建对话框 -->
    <el-dialog v-model="dialog" title="新建一局模拟投注" width="480px">
      <div class="fname">存档名称</div>
      <el-input v-model="newGame.name" placeholder="如：我的第一局" />
      <div class="fname mt-12">玩法模式</div>
      <el-radio-group v-model="newGame.game_mode">
        <el-radio-button value="ssq">双色球</el-radio-button>
        <el-radio-button value="dlt">大乐透</el-radio-button>
        <el-radio-button value="both">双色球 + 大乐透</el-radio-button>
      </el-radio-group>
      <div class="fname mt-12">初始余额（元）</div>
      <el-input-number v-model="newGame.initial_balance" :min="2" :step="100" style="width:100%;" />
      <div class="muted mt-8" style="font-size:12px;">起始日期将从历史数据中随机选择一期的开奖日。</div>
      <template #footer>
        <el-button @click="dialog = false">取消</el-button>
        <el-button type="primary" @click="create">开始游戏</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { api, toastError } from '../api/client'
import { GAMES, comboCount } from '../gameMeta'
import BallNumber from '../components/BallNumber.vue'
import NumberGrid from '../components/NumberGrid.vue'

const MODE_LABEL = { ssq: '双色球', dlt: '大乐透', both: '双色球 + 大乐透' }

const saves = ref([])
const currentId = ref(null)
const state = ref(null)
const lastReveal = ref(null)
const front = ref([])
const back = ref([])
const dialog = ref(false)
const newGame = ref({ name: '', game_mode: 'ssq', initial_balance: 1000 })

const nextGame = computed(() => state.value?.next_draw?.game_type || 'ssq')
const nextMeta = computed(() => GAMES[nextGame.value])
const nextColor = computed(() => nextGame.value === 'ssq' ? 'var(--red)' : 'var(--amber)')

const cost = computed(() => comboCount(nextGame.value, front.value, back.value))
const canBet = computed(() => {
  if (!state.value || !state.value.next_draw) return false
  const c = comboCount(nextGame.value, front.value, back.value)
  return c > 0 && c * 2 <= state.value.balance
})

const logsReversed = computed(() => [...(state.value?.logs || [])].reverse())
const logSum = computed(() => {
  const logs = state.value?.logs || []
  return {
    cost: logs.reduce((s, l) => s + l.cost, 0),
    win: logs.reduce((s, l) => s + (l.winnings || 0), 0),
  }
})

async function loadSaves() { saves.value = await api.gameList() }
async function loadState(id) {
  state.value = await api.gameState(id)
  front.value = []
  back.value = []
}

async function select(id) { currentId.value = id; try { await loadState(id) } catch (e) { toastError(e) } }
async function remove(id) {
  try { await api.gameDelete(id); if (currentId.value === id) { currentId.value = null; state.value = null } await loadSaves() } catch (e) { toastError(e) }
}
async function create() {
  try {
    const g = await api.gameCreate(newGame.value)
    dialog.value = false
    newGame.value = { name: '', game_mode: 'ssq', initial_balance: 1000 }
    await loadSaves()
    await select(g.id)
  } catch (e) { toastError(e) }
}

async function placeBet() {
  try {
    await api.gameBet(currentId.value, front.value, back.value)
    ElMessage.success('已投注')
    await loadState(currentId.value)
  } catch (e) { toastError(e) }
}

async function reveal() {
  try {
    const r = await api.gameReveal(currentId.value)
    lastReveal.value = r
    await loadState(currentId.value)
    await loadSaves()
  } catch (e) { toastError(e) }
}

onMounted(async () => { try { await loadSaves() } catch (e) { toastError(e) } })
</script>

<style scoped>
.game-layout { display: grid; grid-template-columns: 280px 1fr; gap: 16px; }
.saves { min-height: 300px; }
.save-item { padding: 12px; border: 1px solid var(--line); border-radius: var(--radius-sm); cursor: pointer; margin-bottom: 8px; transition: border-color 0.12s ease; }
.save-item:hover { border-color: var(--line-strong); }
.save-item.active { border-color: var(--ok); background: var(--surface-2); }
.save-name { font-weight: 600; }
.save-bal { margin-top: 4px; font-size: 13px; color: var(--ink-dim); }
.dot { width: 9px; height: 9px; border-radius: 50%; flex: none; }
.balance { font-size: 34px; font-weight: 800; letter-spacing: 0.01em; }
.fname { font-size: 12px; color: var(--ink-faint); margin-bottom: 8px; }
.empty { text-align: center; padding: 60px; }
.finished { padding: 20px; text-align: center; }
.next-type { font-size: 13px; font-weight: 600; }
.pending { padding: 8px 0; }
.reveal { border-color: var(--line-strong); animation: glow 0.5s ease; }
@keyframes glow { from { box-shadow: 0 0 0 2px color-mix(in srgb, var(--gold) 40%, transparent); } to { box-shadow: none; } }
@media (max-width: 980px) { .game-layout { grid-template-columns: 1fr; } }
</style>