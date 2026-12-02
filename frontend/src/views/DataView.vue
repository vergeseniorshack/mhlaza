<template>
  <div>
    <!-- 顶部：玩法 + 更新 -->
    <div class="row gap-12 mb-12" style="flex-wrap: wrap;">
      <el-radio-group v-model="game" @change="loadAll">
        <el-radio-button value="ssq">双色球</el-radio-button>
        <el-radio-button value="dlt">大乐透</el-radio-button>
      </el-radio-group>
      <div class="grow"></div>
      <el-dropdown @command="doUpdate" :disabled="running">
        <el-button type="primary" :loading="running">
          {{ running ? '抓取中…' : '更新数据' }}
        </el-button>
        <template #dropdown>
          <el-dropdown-menu>
            <el-dropdown-item command="both">更新双色球 + 大乐透</el-dropdown-item>
            <el-dropdown-item command="ssq">仅更新双色球</el-dropdown-item>
            <el-dropdown-item command="dlt">仅更新大乐透</el-dropdown-item>
          </el-dropdown-menu>
        </template>
      </el-dropdown>
    </div>

    <!-- 统计卡 -->
    <div class="stats">
      <div class="stat" v-for="s in stats" :key="s.label">
        <div class="stat-label">{{ s.label }}</div>
        <div class="stat-value num">{{ s.value }}</div>
      </div>
    </div>

    <!-- 最新一期 -->
    <div class="panel mb-12" v-if="latest">
      <div class="panel-title">
        <span class="eyebrow">{{ GAMES[game].name }} · 最新一期</span>
      </div>
      <div class="row gap-16" style="flex-wrap: wrap;">
        <div>
          <div class="faint" style="font-size:12px;">期号 / 日期</div>
          <div class="num" style="font-size:16px; margin-top:4px;">{{ latest.issue }} <span class="faint num">· {{ latest.date }}</span></div>
        </div>
        <div class="grow"></div>
        <div class="row gap-8">
          <BallNumber v-for="n in latest.front" :key="n" :n="n" :game="game" zone="front" />
          <BallNumber v-for="n in latest.back" :key="'b'+n" :n="n" :game="game" zone="back" />
        </div>
      </div>
    </div>

    <!-- 走势星图（签名元素） -->
    <div class="panel mb-12">
      <div class="panel-title">
        <span class="eyebrow">号码星图 · 近 {{ trendN }} 期走势</span>
        <span class="grow"></span>
        <span class="faint" style="font-size:12px;">纵轴为号码，横轴按期推进</span>
      </div>
      <EChart :option="trendOption" height="360px" />
    </div>

    <!-- 频率 / 遗漏 -->
    <div class="two-col">
      <div class="panel">
        <div class="panel-title"><span class="eyebrow">出现频率</span></div>
        <EChart :option="freqOption" height="300px" />
      </div>
      <div class="panel">
        <div class="panel-title"><span class="eyebrow">当前遗漏</span></div>
        <EChart :option="missOption" height="300px" />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { api, toastError } from '../api/client'
import { GAMES, range } from '../gameMeta'
import BallNumber from '../components/BallNumber.vue'
import EChart from '../components/EChart.vue'

const LINE = 'rgba(150,174,210,0.16)'
const DIM = '#9aa9c2'
const FAINT = '#66748f'

const game = ref('ssq')
const status = ref(null)
const draws = ref([])
const summary = ref(null)
const running = ref(false)
const latest = ref(null)
const trendN = 30

const meta = computed(() => GAMES[game.value])
const stats = computed(() => {
  const s = status.value ? status.value[game.value] : null
  return [
    { label: '历史期数', value: s ? s.count : '—' },
    { label: '最新期号', value: s && s.latest_issue ? s.latest_issue : '—' },
    { label: '最新开奖日', value: s && s.latest_date ? s.latest_date : '—' },
    { label: '抓取状态', value: s && s.running ? '抓取中…' : '就绪' },
  ]
})

const frontColor = computed(() => game.value === 'ssq' ? '#e5484d' : '#f5a524')
const backColor = computed(() => game.value === 'ssq' ? '#2e7cf6' : '#14b8a6')

const trendOption = computed(() => {
  const issues = draws.value.map(d => d.issue)
  const fp = [], bp = []
  draws.value.forEach((d, i) => {
    d.front.forEach(n => fp.push([i, n]))
    d.back.forEach(n => bp.push([i, n]))
  })
  const m = meta.value
  return {
    backgroundColor: 'transparent',
    textStyle: { color: DIM },
    tooltip: { trigger: 'item', formatter: p => `${m.front.label}: ${p.value[1]}` },
    grid: { left: 40, right: 20, top: 20, bottom: 50 },
    xAxis: { type: 'category', data: issues, axisLine: { lineStyle: { color: LINE } }, axisLabel: { color: FAINT, fontSize: 10 }, axisTick: { show: false } },
    yAxis: { type: 'value', min: m.front.min - 1, max: m.front.max + 1, splitLine: { lineStyle: { color: LINE } }, axisLabel: { color: FAINT }, interval: 5 },
    series: [
      { type: 'scatter', data: fp, symbolSize: 11, itemStyle: { color: frontColor.value, shadowBlur: 10, shadowColor: frontColor.value }, z: 2 },
      { type: 'scatter', data: bp, symbolSize: 15, symbol: 'diamond', itemStyle: { color: backColor.value, shadowBlur: 12, shadowColor: backColor.value }, z: 3 },
    ],
  }
})

function makeBarSeries(dataMap, lo, hi, itemColor) {
  const keys = range(lo, hi)
  return keys.map(k => ({ label: k, value: Number(dataMap[k]) || 0 }))
}

const freqOption = computed(() => {
  const f = summary.value ? summary.value.front.frequencies : {}
  const m = meta.value
  const vals = makeBarSeries(f, m.front.min, m.front.max, frontColor.value)
  return barOption(vals.map(v => v.value), vals.map(v => v.label), frontColor.value)
})

const missOption = computed(() => {
  const om = summary.value ? summary.value.front.omissions : {}
  const m = meta.value
  const keys = range(m.front.min, m.front.max)
  const vals = keys.map(k => om[k] ? om[k].current : 0)
  return barOption(vals, keys, backColor.value)
})

function barOption(data, labels, color) {
  return {
    backgroundColor: 'transparent',
    textStyle: { color: DIM },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: 36, right: 12, top: 16, bottom: 28 },
    xAxis: { type: 'category', data: labels, axisLine: { lineStyle: { color: LINE } }, axisLabel: { color: FAINT, fontSize: 9, interval: 2 }, axisTick: { show: false } },
    yAxis: { type: 'value', splitLine: { lineStyle: { color: LINE } }, axisLabel: { color: FAINT } },
    series: [{ type: 'bar', data, itemStyle: { color, borderRadius: [3, 3, 0, 0] }, barMaxWidth: 14 }],
  }
}

async function loadAll() {
  try {
    const [st, ds, sm, lt] = await Promise.all([
      api.dataStatus(),
      api.draws(game.value, { lastN: trendN }),
      api.summary(game.value),
      api.latest(game.value),
    ])
    status.value = st
    draws.value = ds
    summary.value = sm
    latest.value = lt
  } catch (e) {
    toastError(e)
  }
}

async function doUpdate(which) {
  try {
    await api.updateData(which)
    running.value = true
    poll()
  } catch (e) { toastError(e) }
}

let pollTimer = null
async function poll() {
  if (pollTimer) return
  pollTimer = setInterval(async () => {
    try {
      const st = await api.dataStatus()
      status.value = st
      const busy = (st.ssq && st.ssq.running) || (st.dlt && st.dlt.running)
      if (!busy) {
        clearInterval(pollTimer)
        pollTimer = null
        running.value = false
        await loadAll()
        ElMessage.success('数据已更新')
      }
    } catch (e) { /* 轮询失败忽略 */ }
  }, 2000)
}

onMounted(loadAll)
</script>

<style scoped>
.stats { display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; margin-bottom: 16px; }
.stat { padding: 16px 18px; border: 1px solid var(--line); border-radius: var(--radius); background: var(--surface); }
.stat-label { font-size: 12px; color: var(--ink-faint); }
.stat-value { font-size: 22px; font-weight: 700; margin-top: 6px; }
.two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
@media (max-width: 900px) {
  .stats { grid-template-columns: repeat(2, 1fr); }
  .two-col { grid-template-columns: 1fr; }
}
</style>