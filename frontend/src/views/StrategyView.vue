<template>
  <div class="strategy-layout">
    <!-- 左：策略列表 -->
    <div class="panel strat-list">
      <div class="panel-title">
        <span class="eyebrow">我的策略</span>
        <span class="grow"></span>
        <el-button size="small" type="primary" @click="openCreate">新建</el-button>
      </div>
      <div v-if="!strategies.length" class="muted" style="padding: 24px 0; text-align:center;">
        还没有策略。点击「新建」制定第一条策略。
      </div>
      <div
        v-for="s in strategies"
        :key="s.id"
        class="strat-item"
        :class="{ active: currentId === s.id }"
        @click="select(s)"
      >
        <div class="row gap-8">
          <span class="dot" :style="{ background: kindColor(s.kind) }"></span>
          <div class="grow">
            <div class="strat-name">{{ s.name }}</div>
            <div class="strat-meta faint" style="font-size:11px;">{{ KIND_LABEL[s.kind] }} · {{ GAMES[s.game_type].name }}</div>
          </div>
          <el-button text size="small" @click.stop="openEdit(s)">编辑</el-button>
          <el-button text size="small" @click.stop="remove(s.id)">删除</el-button>
        </div>
      </div>
    </div>

    <!-- 右：回测 -->
    <div class="grow">
      <div class="panel mb-12">
        <div class="panel-title"><span class="eyebrow">回测设置</span></div>
        <div v-if="current" class="row gap-16" style="flex-wrap: wrap; align-items: flex-end;">
          <div>
            <div class="fname">策略</div>
            <div style="font-weight:600; margin-top:2px;">{{ current.name }} <span class="faint" style="font-weight:400;">({{ KIND_LABEL[current.kind] }})</span></div>
          </div>
          <div>
            <div class="fname">起始日期</div>
            <el-date-picker v-model="range" type="daterange" value-format="YYYY-MM-DD" start-placeholder="开始" end-placeholder="结束" style="width: 260px;" />
          </div>
          <div>
            <div class="fname">浮动奖</div>
            <el-switch v-model="assumeFloat" active-text="按假设金额" />
          </div>
          <div class="grow"></div>
          <el-button type="primary" :loading="running" @click="runBacktest">开始回测</el-button>
        </div>
        <div v-else class="muted">请从左侧选择或新建一个策略。</div>
      </div>

      <!-- 结果 -->
      <template v-if="result">
        <div class="stats mb-12">
          <div class="stat" v-for="c in resultCards" :key="c.label">
            <div class="stat-label">{{ c.label }}</div>
            <div class="stat-value num" :style="{ color: c.color }">{{ c.value }}</div>
          </div>
        </div>

        <div class="two-col mb-12">
          <div class="panel">
            <div class="panel-title"><span class="eyebrow">各等奖中奖注数</span></div>
            <table class="tier-table">
              <thead><tr><th>奖级</th><th>名称</th><th class="num">中奖注数</th></tr></thead>
              <tbody>
                <tr v-for="t in tierRows" :key="t.tier">
                  <td class="num">{{ t.tier }}</td>
                  <td>{{ t.name }}</td>
                  <td class="num" :style="{ color: t.count > 0 ? 'var(--gold)' : 'var(--ink-faint)' }">{{ t.count }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div class="panel">
            <div class="panel-title"><span class="eyebrow">累计盈亏曲线</span></div>
            <EChart :option="roiOption" height="280px" />
          </div>
        </div>

        <div class="panel">
          <div class="panel-title"><span class="eyebrow">中奖明细</span><span class="grow"></span><span class="faint" style="font-size:12px;">最多显示 500 条</span></div>
          <el-table :data="result.win_details" size="small" max-height="360" style="width:100%;">
            <el-table-column prop="date" label="日期" width="110" />
            <el-table-column prop="issue" label="期号" />
            <el-table-column label="开奖号码">
              <template #default="{ row }">
                <span class="row gap-6">
                  <BallNumber v-for="n in row.front" :key="n" :n="n" :game="gameType" zone="front" :size="20" />
                  <BallNumber v-for="n in row.back" :key="'b'+n" :n="n" :game="gameType" zone="back" :size="20" />
                </span>
              </template>
            </el-table-column>
            <el-table-column label="中奖" width="140">
              <template #default="{ row }">
                <span class="num" style="color: var(--gold);">{{ tierText(row.tiers) }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="winnings" label="中奖金额" width="110">
              <template #default="{ row }"><span class="num">{{ row.winnings }}</span></template>
            </el-table-column>
          </el-table>
        </div>
      </template>
    </div>

    <!-- 新建/编辑对话框 -->
    <el-dialog v-model="dialog" :title="form.id ? '编辑策略' : '新建策略'" width="640px">
      <div class="row gap-12 mb-12">
        <div class="grow">
          <div class="fname">名称</div>
          <el-input v-model="form.name" placeholder="如：守号 01-07" />
        </div>
        <div>
          <div class="fname">玩法</div>
          <el-radio-group v-model="form.game_type">
            <el-radio-button value="ssq">双色球</el-radio-button>
            <el-radio-button value="dlt">大乐透</el-radio-button>
          </el-radio-group>
        </div>
      </div>
      <div class="fname mb-12">策略类型</div>
      <el-select v-model="form.kind" style="width:100%;" @change="onKindChange">
        <el-option v-for="(v, k) in kinds" :key="k" :value="k" :label="v.label">
          <span>{{ v.label }}</span><span class="faint" style="float:right; font-size:11px;">{{ v.desc }}</span>
        </el-option>
      </el-select>
      <div class="muted" style="font-size:12px; margin-top:6px;">{{ kinds[form.kind]?.desc }}</div>

      <div class="mt-16" v-if="form.kind === 'fixed'">
        <div class="fname mb-12">{{ meta.front.label }}（选 {{ meta.front.count }} 个）</div>
        <NumberGrid v-model="form.front" :min="meta.front.min" :max="meta.front.max" :color="meta.front.color" />
        <div class="fname mt-12 mb-12">{{ meta.back.label }}（选 {{ meta.back.count }} 个）</div>
        <NumberGrid v-model="form.back" :min="meta.back.min" :max="meta.back.max" :color="meta.back.color" />
      </div>

      <div class="mt-16" v-else-if="form.kind === 'kilkeep'">
        <div class="fname mb-12">胆码 · {{ meta.front.label }}</div>
        <NumberGrid v-model="form.dan_front" :min="meta.front.min" :max="meta.front.max" :color="meta.front.color" />
        <div class="fname mt-12 mb-12">胆码 · {{ meta.back.label }}</div>
        <NumberGrid v-model="form.dan_back" :min="meta.back.min" :max="meta.back.max" :color="meta.back.color" />
        <div class="row gap-12 mt-16">
          <div class="grow"><div class="fname">拖码来源</div>
            <el-select v-model="form.fill"><el-option value="random" label="随机" /><el-option value="hot" label="热号" /><el-option value="cold" label="冷号" /></el-select>
          </div>
          <div class="grow"><div class="fname">每期注数</div><el-input-number v-model="form.tickets" :min="1" :max="50" /></div>
          <div class="grow"><div class="fname">候选 Top N</div><el-input-number v-model="form.top" :min="3" :max="33" /></div>
        </div>
      </div>

      <div class="mt-16" v-else-if="form.kind === 'composite'">
        <div class="row gap-12">
          <div class="grow"><div class="fname">和值区间</div><el-input-number v-model="form.sum_min" :min="1" /> ~ <el-input-number v-model="form.sum_max" :min="form.sum_min" /></div>
          <div class="grow"><div class="fname">奇数个数</div><el-input-number v-model="form.odd_min" :min="0" /> ~ <el-input-number v-model="form.odd_max" :min="form.odd_min" /></div>
        </div>
        <div class="row gap-12 mt-12">
          <div class="grow"><div class="fname">大数个数</div><el-input-number v-model="form.big_min" :min="0" /> ~ <el-input-number v-model="form.big_max" :min="form.big_min" /></div>
          <div class="grow"><div class="fname">胆码 · {{ meta.front.label }}</div><NumberGrid v-model="form.dan_front" :min="meta.front.min" :max="meta.front.max" :color="meta.front.color" /></div>
        </div>
        <div class="row gap-16 mt-12" style="align-items:center;">
          <el-switch v-model="form.no_consecutive" active-text="排除连号" />
          <div class="grow"><div class="fname">每期注数</div><el-input-number v-model="form.tickets" :min="1" :max="50" /></div>
        </div>
      </div>

      <div class="mt-16" v-else>
        <div class="row gap-12">
          <div class="grow" v-if="form.kind === 'hot' || form.kind === 'cold'">
            <div class="fname">{{ meta.front.label }}候选 Top N</div><el-input-number v-model="form.top_front" :min="3" :max="33" />
          </div>
          <div class="grow" v-if="form.kind === 'hot' || form.kind === 'cold'">
            <div class="fname">{{ meta.back.label }}候选 Top N</div><el-input-number v-model="form.top_back" :min="2" :max="16" />
          </div>
          <div class="grow" v-if="form.kind === 'random'"><div class="fname">随机种子</div><el-input-number v-model="form.seed" /></div>
          <div class="grow"><div class="fname">每期注数</div><el-input-number v-model="form.tickets" :min="1" :max="50" /></div>
        </div>
      </div>

      <div class="mt-16">
        <div class="fname">高级参数 JSON（可选，覆盖上面设置）</div>
        <el-input v-model="form.paramsJson" type="textarea" :rows="3" placeholder='{"tickets":1, ...}' style="font-family: var(--mono); font-size:12px;" />
      </div>

      <template #footer>
        <el-button @click="dialog = false">取消</el-button>
        <el-button type="primary" @click="save">保存策略</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { api, toastError } from '../api/client'
import { GAMES } from '../gameMeta'
import BallNumber from '../components/BallNumber.vue'
import NumberGrid from '../components/NumberGrid.vue'
import EChart from '../components/EChart.vue'

const KIND_LABEL = { hot: '热号', cold: '冷号', fixed: '守号', random: '随机', composite: '条件组合', kilkeep: '胆拖' }
const KIND_COLOR = { hot: 'var(--red)', cold: 'var(--blue)', fixed: 'var(--gold)', random: 'var(--teal)', composite: 'var(--amber)', kilkeep: 'var(--ok)' }
function kindColor(k) { return KIND_COLOR[k] || 'var(--ink-faint)' }

const strategies = ref([])
const kinds = ref({})
const currentId = ref(null)
const current = computed(() => strategies.value.find(s => s.id === currentId.value))
const range = ref(null)
const assumeFloat = ref(true)
const running = ref(false)
const result = ref(null)
const dialog = ref(false)

const gameType = computed(() => current.value?.game_type || 'ssq')
const meta = computed(() => GAMES[form.value.game_type])

const blankForm = () => ({
  id: null, name: '', game_type: 'ssq', kind: 'hot', tickets: 1,
  front: [], back: [], dan_front: [], dan_back: [], kill_front: [], kill_back: [],
  fill: 'random', top: 8, top_front: 8, top_back: 4, seed: 20240101,
  sum_min: 60, sum_max: 160, odd_min: 2, odd_max: 5, big_min: 2, big_max: 5,
  no_consecutive: false, paramsJson: '',
})
const form = ref(blankForm())

function onKindChange() {
  const f = form.value
  const fd = kinds.value[f.kind]?.defaults || {}
  Object.assign(f, { ...blankForm(), id: f.id, name: f.name, game_type: f.game_type, kind: f.kind, tickets: fd.tickets ?? 1 })
}

async function loadKinds() { kinds.value = await api.strategyKinds() }
async function loadStrategies() { strategies.value = await api.strategies() }

function openCreate() {
  form.value = blankForm()
  dialog.value = true
}

function openEdit(s) {
  const f = blankForm()
  const p = s.params || {}
  f.id = s.id; f.name = s.name; f.game_type = s.game_type; f.kind = s.kind
  f.tickets = p.tickets ?? 1
  f.front = p.front || []
  f.back = p.back || []
  f.dan_front = p.dan_front || []
  f.dan_back = p.dan_back || []
  f.kill_front = p.kill_front || []
  f.kill_back = p.kill_back || []
  f.fill = p.fill || 'random'
  f.top = p.top ?? 8
  f.top_front = p.top_front ?? 8
  f.top_back = p.top_back ?? 4
  f.seed = p.seed ?? 20240101
  if (p.sum_range) { f.sum_min = p.sum_range[0]; f.sum_max = p.sum_range[1] }
  if (p.odd_range) { f.odd_min = p.odd_range[0]; f.odd_max = p.odd_range[1] }
  if (p.big_range) { f.big_min = p.big_range[0]; f.big_max = p.big_range[1] }
  f.no_consecutive = !!p.no_consecutive
  form.value = f
  dialog.value = true
}

function select(s) { currentId.value = s.id }

async function remove(id) {
  try {
    await api.deleteStrategy(id)
    if (currentId.value === id) currentId.value = null
    await loadStrategies()
    ElMessage.success('已删除')
  } catch (e) { toastError(e) }
}

async function save() {
  const f = form.value
  if (!f.name) return toastError(new Error('请填写策略名称'))
  const p = {}
  if (f.kind === 'fixed') {
    p.front = f.front; p.back = f.back
  } else {
    p.tickets = f.tickets
    if (f.kind === 'hot' || f.kind === 'cold') { p.top_front = f.top_front; p.top_back = f.top_back }
    if (f.kind === 'random') { p.seed = f.seed }
    if (f.kind === 'kilkeep') { p.dan_front = f.dan_front; p.dan_back = f.dan_back; p.fill = f.fill; p.top = f.top }
    if (f.kind === 'composite') {
      p.sum_range = [f.sum_min, f.sum_max]
      p.odd_range = [f.odd_min, f.odd_max]
      p.big_range = [f.big_min, f.big_max]
      p.no_consecutive = f.no_consecutive
      p.dan_front = f.dan_front; p.dan_back = f.dan_back
      p.back_kind = 'random'
    }
  }
  if (f.paramsJson && f.paramsJson.trim()) {
    try { Object.assign(p, JSON.parse(f.paramsJson)) }
    catch { return toastError(new Error('高级参数 JSON 格式错误')) }
  }
  const body = { name: f.name, game_type: f.game_type, kind: f.kind, params: p }
  try {
    if (f.id) await api.updateStrategy(f.id, body)
    else { const created = await api.createStrategy(body); currentId.value = created.id }
    dialog.value = false
    await loadStrategies()
    ElMessage.success('已保存')
  } catch (e) { toastError(e) }
}

async function runBacktest() {
  if (!current.value) return toastError(new Error('请先选择策略'))
  running.value = true
  try {
    result.value = await api.backtestStrategy({
      game_type: current.value.game_type,
      kind: current.value.kind,
      params: current.value.params,
      start: range.value?.[0], end: range.value?.[1],
      assume_float: assumeFloat.value,
      seed: current.value.params?.seed || 20240101,
    })
  } catch (e) { toastError(e) }
  finally { running.value = false }
}

const resultCards = computed(() => {
  const r = result.value
  if (!r) return []
  return [
    { label: '回测期数', value: r.draw_count, color: 'var(--ink)' },
    { label: '总投入 (元)', value: r.total_cost, color: 'var(--ink)' },
    { label: '总中奖 (元)', value: r.total_winnings, color: 'var(--gold)' },
    { label: '净盈亏 (元)', value: r.profit >= 0 ? '+' + r.profit : r.profit, color: r.profit >= 0 ? 'var(--ok)' : 'var(--danger)' },
    { label: '收益率', value: (r.roi * 100).toFixed(2) + '%', color: r.roi >= 0 ? 'var(--ok)' : 'var(--danger)' },
    { label: '中奖期数 / 总', value: `${r.win_draws} / ${r.draw_count}`, color: 'var(--ink)' },
  ]
})

const tierRows = computed(() => {
  const r = result.value
  if (!r) return []
  const names = r.tier_names
  return Object.keys(names).sort((a, b) => a - b).map(t => ({ tier: t, name: names[t], count: r.tier_counts[t] || 0 }))
})

const roiOption = computed(() => {
  const r = result.value
  const s = r.series
  return {
    backgroundColor: 'transparent', textStyle: { color: '#9aa9c2' },
    tooltip: { trigger: 'axis' },
    legend: { textStyle: { color: '#9aa9c2' }, top: 0, right: 0, itemWidth: 12, itemHeight: 8 },
    grid: { left: 50, right: 16, top: 30, bottom: 30 },
    xAxis: { type: 'category', data: s.map(x => x.index), axisLine: { lineStyle: { color: 'rgba(150,174,210,0.16)' } }, axisLabel: { color: '#66748f', fontSize: 9 } },
    yAxis: { type: 'value', splitLine: { lineStyle: { color: 'rgba(150,174,210,0.16)' } }, axisLabel: { color: '#66748f' } },
    series: [
      { name: '累计投入', type: 'line', data: s.map(x => x.cum_cost), symbol: 'none', lineStyle: { color: '#9aa9c2', width: 1.4 } },
      { name: '累计中奖', type: 'line', data: s.map(x => x.cum_winnings), symbol: 'none', lineStyle: { color: '#ffd166', width: 1.8 } },
    ],
  }
})

function tierText(tiers) {
  return Object.entries(tiers).map(([t, c]) => `${t}等×${c}`).join(' ')
}

onMounted(async () => {
  try { await loadKinds(); await loadStrategies() } catch (e) { toastError(e) }
})
</script>

<style scoped>
.strategy-layout { display: grid; grid-template-columns: 260px 1fr; gap: 16px; }
.strat-list { min-height: 300px; }
.strat-item { padding: 12px; border: 1px solid var(--line); border-radius: var(--radius-sm); cursor: pointer; margin-bottom: 8px; transition: border-color 0.12s ease, background 0.12s ease; }
.strat-item:hover { border-color: var(--line-strong); }
.strat-item.active { border-color: var(--blue); background: var(--surface-2); }
.strat-name { font-weight: 600; }
.strat-meta { margin-top: 2px; }
.dot { width: 9px; height: 9px; border-radius: 50%; flex: none; }

.stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
.stat { padding: 14px 16px; border: 1px solid var(--line); border-radius: var(--radius); background: var(--surface); }
.stat-label { font-size: 12px; color: var(--ink-faint); }
.stat-value { font-size: 20px; font-weight: 700; margin-top: 6px; }

.two-col { display: grid; grid-template-columns: 320px 1fr; gap: 16px; }
.tier-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.tier-table th, .tier-table td { text-align: left; padding: 7px 6px; border-bottom: 1px solid var(--line); }
.tier-table th { color: var(--ink-faint); font-weight: 500; font-size: 12px; }

.fname { font-size: 12px; color: var(--ink-faint); margin-bottom: 4px; }
@media (max-width: 980px) { .strategy-layout, .two-col { grid-template-columns: 1fr; } .stats { grid-template-columns: 1fr 1fr; } }
</style>