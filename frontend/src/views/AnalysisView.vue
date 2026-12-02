<template>
  <div>
    <div class="row gap-12 mb-12" style="flex-wrap: wrap;">
      <el-radio-group v-model="game" @change="load">
        <el-radio-button value="ssq">双色球</el-radio-button>
        <el-radio-button value="dlt">大乐透</el-radio-button>
      </el-radio-group>
      <el-radio-group v-model="lastN" @change="load">
        <el-radio-button :value="0">全部</el-radio-button>
        <el-radio-button :value="200">近 200</el-radio-button>
        <el-radio-button :value="100">近 100</el-radio-button>
        <el-radio-button :value="50">近 50</el-radio-button>
      </el-radio-group>
      <div class="grow"></div>
      <span class="faint" style="font-size:12px;" v-if="summary">{{ summary.count }} 期样本</span>
    </div>

    <div v-if="summary">
      <!-- 冷热榜 -->
      <div class="panel mb-12">
        <div class="panel-title"><span class="eyebrow">冷热榜 · {{ meta.front.label }}</span></div>
        <div class="hotcold">
          <div class="hc-col">
            <div class="hc-title" :style="{ color: frontColor }">热号</div>
            <div class="hc-balls row gap-8" style="flex-wrap: wrap;">
              <div v-for="[n, c] in hotFront" :key="n" class="hc-item">
                <BallNumber :n="n" :game="game" zone="front" :size="34" />
                <span class="num faint" style="font-size:11px;">{{ c }}</span>
              </div>
            </div>
          </div>
          <div class="hc-col">
            <div class="hc-title" :style="{ color: backColor }">冷号</div>
            <div class="hc-balls row gap-8" style="flex-wrap: wrap;">
              <div v-for="[n, c] in coldFront" :key="n" class="hc-item">
                <BallNumber :n="n" :game="game" zone="front" :size="34" />
                <span class="num faint" style="font-size:11px;">{{ c }}</span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 和值 / 跨度 / AC -->
      <div class="grid3">
        <div class="panel"><div class="panel-title"><span class="eyebrow">和值走势</span></div><EChart :option="lineOpt('和值', series.front_sums)" height="240px" /></div>
        <div class="panel"><div class="panel-title"><span class="eyebrow">跨度走势</span></div><EChart :option="lineOpt('跨度', series.front_spans)" height="240px" /></div>
        <div class="panel"><div class="panel-title"><span class="eyebrow">AC 值</span></div><EChart :option="lineOpt('AC值', series.front_ac)" height="240px" /></div>
      </div>

      <!-- 奇偶 / 大小 / 区间 -->
      <div class="grid3">
        <div class="panel"><div class="panel-title"><span class="eyebrow">奇偶比</span></div><EChart :option="stackOpt2('奇', '偶', series.front_odd, frontCount)" height="240px" /></div>
        <div class="panel"><div class="panel-title"><span class="eyebrow">大小比</span></div><EChart :option="stackOpt2('大', '小', series.front_big, frontCount)" height="240px" /></div>
        <div class="panel"><div class="panel-title"><span class="eyebrow">三区分布</span></div><EChart :option="zoneOpt()" height="240px" /></div>
      </div>

      <!-- 尾数 + 后区频率 + 后区遗漏 -->
      <div class="grid3">
        <div class="panel"><div class="panel-title"><span class="eyebrow">尾数分布</span></div><EChart :option="tailOpt()" height="240px" /></div>
        <div class="panel"><div class="panel-title"><span class="eyebrow">{{ meta.back.label }}频率</span></div><EChart :option="backBar(backFreq, backColor)" height="240px" /></div>
        <div class="panel"><div class="panel-title"><span class="eyebrow">{{ meta.back.label }}遗漏</span></div><EChart :option="backBar(backMiss, backColor)" height="240px" /></div>
      </div>
    </div>

    <div v-else class="panel empty muted">暂无分析数据，请先在「数据」页抓取历史数据。</div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api, toastError } from '../api/client'
import { GAMES, range } from '../gameMeta'
import BallNumber from '../components/BallNumber.vue'
import EChart from '../components/EChart.vue'

const LINE = 'rgba(150,174,210,0.16)'
const DIM = '#9aa9c2'
const FAINT = '#66748f'

const game = ref('ssq')
const lastN = ref(100)
const summary = ref(null)

const meta = computed(() => GAMES[game.value])
const frontColor = computed(() => game.value === 'ssq' ? '#e5484d' : '#f5a524')
const backColor = computed(() => game.value === 'ssq' ? '#2e7cf6' : '#14b8a6')
const frontCount = computed(() => meta.value.front.count)
const series = computed(() => summary.value.series)
const issues = computed(() => series.value.issues)

const hotFront = computed(() => summary.value.front.hot.slice(0, 8))
const coldFront = computed(() => summary.value.front.cold.slice(0, 8))

const backFreq = computed(() => {
  const f = summary.value.back.frequencies
  const m = meta.value
  return range(m.back.min, m.back.max).map(k => ({ label: k, value: f[k] || 0 }))
})
const backMiss = computed(() => {
  const om = summary.value.back.omissions
  const m = meta.value
  return range(m.back.min, m.back.max).map(k => ({ label: k, value: om[k] ? om[k].current : 0 }))
})

function axisCat() {
  return { type: 'category', data: issues.value, axisLine: { lineStyle: { color: LINE } }, axisLabel: { color: FAINT, fontSize: 9 }, axisTick: { show: false } }
}
function axisVal() {
  return { type: 'value', splitLine: { lineStyle: { color: LINE } }, axisLabel: { color: FAINT, fontSize: 10 } }
}

function lineOpt(name, data) {
  return {
    backgroundColor: 'transparent', textStyle: { color: DIM },
    tooltip: { trigger: 'axis' },
    grid: { left: 40, right: 14, top: 24, bottom: 28 },
    xAxis: axisCat(),
    yAxis: axisVal(),
    series: [{ name, type: 'line', data, smooth: false, symbol: 'none', lineStyle: { color: frontColor.value, width: 1.6 }, areaStyle: { color: { type: 'linear', x: 0, y: 0, x2: 0, y2: 1, colorStops: [{ offset: 0, color: frontColor.value + '33' }, { offset: 1, color: frontColor.value + '00' }] } } }],
  }
}

function stackOpt2(a, b, aData, total) {
  const bData = aData.map(v => total - v)
  return {
    backgroundColor: 'transparent', textStyle: { color: DIM },
    tooltip: { trigger: 'axis' },
    legend: { textStyle: { color: DIM }, top: 0, right: 0, itemWidth: 12, itemHeight: 8 },
    grid: { left: 36, right: 14, top: 24, bottom: 28 },
    xAxis: axisCat(),
    yAxis: axisVal(),
    series: [
      { name: a, type: 'bar', stack: 'x', data: aData, itemStyle: { color: frontColor.value } },
      { name: b, type: 'bar', stack: 'x', data: bData, itemStyle: { color: 'rgba(150,174,210,0.28)' } },
    ],
  }
}

function zoneOpt() {
  const z = series.value.front_zones
  return {
    backgroundColor: 'transparent', textStyle: { color: DIM },
    tooltip: { trigger: 'axis' },
    legend: { textStyle: { color: DIM }, top: 0, right: 0, itemWidth: 12, itemHeight: 8 },
    grid: { left: 36, right: 14, top: 24, bottom: 28 },
    xAxis: axisCat(),
    yAxis: axisVal(),
    series: [0, 1, 2].map(i => ({
      name: ['一区', '二区', '三区'][i], type: 'bar', stack: 'z',
      data: z.map(d => d[i]),
      itemStyle: { color: [frontColor.value, backColor.value, '#9a8cff'][i] },
    })),
  }
}

function tailOpt() {
  const t = summary.value.tail_distribution
  const data = range(0, 9).map(k => t[k] || 0)
  return {
    backgroundColor: 'transparent', textStyle: { color: DIM },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: 36, right: 12, top: 16, bottom: 26 },
    xAxis: { type: 'category', data: range(0, 9), axisLine: { lineStyle: { color: LINE } }, axisLabel: { color: FAINT }, axisTick: { show: false } },
    yAxis: axisVal(),
    series: [{ type: 'bar', data, itemStyle: { color: frontColor.value, borderRadius: [3, 3, 0, 0] }, barMaxWidth: 20 }],
  }
}

function backBar(rows, color) {
  return {
    backgroundColor: 'transparent', textStyle: { color: DIM },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    grid: { left: 34, right: 12, top: 16, bottom: 26 },
    xAxis: { type: 'category', data: rows.map(r => r.label), axisLine: { lineStyle: { color: LINE } }, axisLabel: { color: FAINT }, axisTick: { show: false } },
    yAxis: axisVal(),
    series: [{ type: 'bar', data: rows.map(r => r.value), itemStyle: { color, borderRadius: [3, 3, 0, 0] }, barMaxWidth: 16 }],
  }
}

async function load() {
  try {
    summary.value = await api.summary(game.value, lastN.value || null)
  } catch (e) { toastError(e) }
}

onMounted(load)
</script>

<style scoped>
.grid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 16px; margin-bottom: 16px; }
.hotcold { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; }
.hc-title { font-size: 13px; font-weight: 600; margin-bottom: 12px; }
.hc-item { display: flex; flex-direction: column; align-items: center; gap: 4px; }
.empty { text-align: center; padding: 60px; }
@media (max-width: 1100px) { .grid3 { grid-template-columns: 1fr 1fr; } }
@media (max-width: 760px) { .grid3, .hotcold { grid-template-columns: 1fr; } }
</style>