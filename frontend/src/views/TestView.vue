<template>
  <div>
    <div class="row gap-12 mb-12" style="flex-wrap: wrap; align-items: flex-end;">
      <el-radio-group v-model="game">
        <el-radio-button value="ssq">双色球</el-radio-button>
        <el-radio-button value="dlt">大乐透</el-radio-button>
      </el-radio-group>
      <div>
        <div class="fname">回测区间（可选）</div>
        <el-date-picker v-model="range" type="daterange" value-format="YYYY-MM-DD" start-placeholder="开始" end-placeholder="结束" style="width: 250px;" />
      </div>
      <div class="grow"></div>
      <div class="faint" style="font-size:13px;">共 <span class="num" style="color:var(--gold);">{{ totalCombos }}</span> 注 · 单期成本 <span class="num" style="color:var(--gold);">{{ totalCombos * 2 }}</span> 元</div>
      <el-button type="primary" :loading="running" @click="run">开始回测</el-button>
    </div>

    <!-- 注列表 -->
    <div class="notes">
      <div v-for="(note, i) in notes" :key="i" class="panel note">
        <div class="note-head">
          <span class="num" style="font-weight:700; color: var(--ink-faint);">{{ String(i + 1).padStart(2, '0') }}</span>
          <span class="faint" style="font-size:12px;">
            {{ meta.front.label }} {{ note.front.length }}/{{ meta.front.count }} · {{ meta.back.label }} {{ note.back.length }}/{{ meta.back.count }}
            · <span class="num">{{ comboCount(game, note.front, note.back) }}</span> 注
          </span>
          <el-button text size="small" @click="removeNote(i)" :disabled="notes.length <= 1">移除</el-button>
        </div>
        <div class="fname">{{ meta.front.label }}（≥{{ meta.front.count }} 个即复式）</div>
        <NumberGrid v-model="note.front" :min="meta.front.min" :max="meta.front.max" :color="meta.front.color" />
        <div class="fname mt-12">{{ meta.back.label }}（≥{{ meta.back.count }} 个即复式）</div>
        <NumberGrid v-model="note.back" :min="meta.back.min" :max="meta.back.max" :color="meta.back.color" />
        <div class="pick-preview mt-12 row gap-8">
          <BallNumber v-for="n in note.front" :key="'f'+n" :n="n" :game="game" zone="front" :size="26" />
          <BallNumber v-for="n in note.back" :key="'b'+n" :n="n" :game="game" zone="back" :size="26" />
        </div>
      </div>
    </div>

    <el-button class="mt-12" :disabled="notes.length >= 5" @click="addNote">+ 添加一注（最多 5 注）</el-button>

    <!-- 结果 -->
    <template v-if="result">
      <div class="stats mt-16">
        <div class="stat" v-for="c in cards" :key="c.label">
          <div class="stat-label">{{ c.label }}</div>
          <div class="stat-value num" :style="{ color: c.color }">{{ c.value }}</div>
        </div>
      </div>

      <div class="two-col mt-12">
        <div class="panel">
          <div class="panel-title"><span class="eyebrow">各等奖中奖注数</span></div>
          <table class="tier-table">
            <thead><tr><th>奖级</th><th>名称</th><th class="num">中奖注数</th></tr></thead>
            <tbody>
              <tr v-for="t in tierRows" :key="t.tier">
                <td class="num">{{ t.tier }}</td><td>{{ t.name }}</td>
                <td class="num" :style="{ color: t.count > 0 ? 'var(--gold)' : 'var(--ink-faint)' }">{{ t.count }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        <div class="panel">
          <div class="panel-title"><span class="eyebrow">累计中奖曲线</span></div>
          <EChart :option="roiOption" height="300px" />
        </div>
      </div>

      <div class="panel mt-12">
        <div class="panel-title"><span class="eyebrow">命中明细</span><span class="grow"></span><span class="faint" style="font-size:12px;">最多显示 500 条</span></div>
        <el-table :data="result.win_details" size="small" max-height="360" style="width:100%;">
          <el-table-column prop="date" label="日期" width="110" />
          <el-table-column prop="issue" label="期号" />
          <el-table-column label="开奖号码">
            <template #default="{ row }">
              <span class="row gap-6">
                <BallNumber v-for="n in row.front" :key="n" :n="n" :game="game" zone="front" :size="20" />
                <BallNumber v-for="n in row.back" :key="'b'+n" :n="n" :game="game" zone="back" :size="20" />
              </span>
            </template>
          </el-table-column>
          <el-table-column label="中奖" width="150">
            <template #default="{ row }"><span class="num" style="color:var(--gold);">{{ tierText(row.tiers) }}</span></template>
          </el-table-column>
          <el-table-column prop="winnings" label="中奖金额" width="110">
            <template #default="{ row }"><span class="num">{{ row.winnings }}</span></template>
          </el-table-column>
        </el-table>
      </div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { api, toastError } from '../api/client'
import { GAMES, comboCount } from '../gameMeta'
import BallNumber from '../components/BallNumber.vue'
import NumberGrid from '../components/NumberGrid.vue'
import EChart from '../components/EChart.vue'

const game = ref('ssq')
const notes = ref([{ front: [], back: [] }])
const range = ref(null)
const running = ref(false)
const result = ref(null)

const meta = computed(() => GAMES[game.value])
const totalCombos = computed(() => notes.value.reduce((s, n) => s + comboCount(game.value, n.front, n.back), 0))

function addNote() { if (notes.value.length < 5) notes.value.push({ front: [], back: [] }) }
function removeNote(i) { if (notes.value.length > 1) notes.value.splice(i, 1) }

async function run() {
  const tickets = notes.value.filter(n => n.front.length >= meta.value.front.count && n.back.length >= meta.value.back.count)
  if (!tickets.length) return toastError(new Error(`请至少完整选择一注（${meta.value.front.label}≥${meta.value.front.count}、${meta.value.back.label}≥${meta.value.back.count}）`))
  running.value = true
  try {
    result.value = await api.backtestNumbers({
      game_type: game.value,
      tickets,
      start: range.value?.[0], end: range.value?.[1],
      assume_float: true,
    })
  } catch (e) { toastError(e) }
  finally { running.value = false }
}

const cards = computed(() => {
  const r = result.value
  if (!r) return []
  return [
    { label: '回测期数', value: r.draw_count, color: 'var(--ink)' },
    { label: '总投入 (元)', value: r.total_cost, color: 'var(--ink)' },
    { label: '总中奖 (元)', value: r.total_winnings, color: 'var(--gold)' },
    { label: '中奖期数', value: r.win_draws, color: 'var(--ink)' },
    { label: '中奖注数', value: r.win_count, color: 'var(--gold)' },
    { label: '净盈亏 (元)', value: r.profit >= 0 ? '+' + r.profit : r.profit, color: r.profit >= 0 ? 'var(--ok)' : 'var(--danger)' },
  ]
})

const tierRows = computed(() => {
  const r = result.value
  if (!r) return []
  return Object.keys(r.tier_names).sort((a, b) => a - b).map(t => ({ tier: t, name: r.tier_names[t], count: r.tier_counts[t] || 0 }))
})

const roiOption = computed(() => {
  const r = result.value
  return {
    backgroundColor: 'transparent', textStyle: { color: '#9aa9c2' },
    tooltip: { trigger: 'axis' },
    legend: { textStyle: { color: '#9aa9c2' }, top: 0, right: 0, itemWidth: 12, itemHeight: 8 },
    grid: { left: 50, right: 16, top: 30, bottom: 30 },
    xAxis: { type: 'category', data: r.series.map(x => x.index), axisLine: { lineStyle: { color: 'rgba(150,174,210,0.16)' } }, axisLabel: { color: '#66748f', fontSize: 9 } },
    yAxis: { type: 'value', splitLine: { lineStyle: { color: 'rgba(150,174,210,0.16)' } }, axisLabel: { color: '#66748f' } },
    series: [
      { name: '累计投入', type: 'line', data: r.series.map(x => x.cum_cost), symbol: 'none', lineStyle: { color: '#9aa9c2', width: 1.4 } },
      { name: '累计中奖', type: 'line', data: r.series.map(x => x.cum_winnings), symbol: 'none', lineStyle: { color: '#ffd166', width: 1.8 } },
    ],
  }
})

function tierText(tiers) { return Object.entries(tiers).map(([t, c]) => `${t}等×${c}`).join(' ') }
</script>

<style scoped>
.notes { display: grid; grid-template-columns: 1fr; gap: 14px; }
.note-head { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
.fname { font-size: 12px; color: var(--ink-faint); margin-bottom: 8px; }
.pick-preview { min-height: 28px; }
.stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
.stat { padding: 14px 16px; border: 1px solid var(--line); border-radius: var(--radius); background: var(--surface); }
.stat-label { font-size: 12px; color: var(--ink-faint); }
.stat-value { font-size: 20px; font-weight: 700; margin-top: 6px; }
.two-col { display: grid; grid-template-columns: 320px 1fr; gap: 16px; }
.tier-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.tier-table th, .tier-table td { text-align: left; padding: 7px 6px; border-bottom: 1px solid var(--line); }
.tier-table th { color: var(--ink-faint); font-weight: 500; font-size: 12px; }
@media (max-width: 980px) { .two-col { grid-template-columns: 1fr; } .stats { grid-template-columns: 1fr 1fr; } }
</style>