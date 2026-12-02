<template>
  <div class="shell">
    <aside class="side">
      <div class="brand">
        <div class="brand-balls">
          <span class="mini-ball ssq-front"></span>
          <span class="mini-ball dlt-back"></span>
        </div>
        <div>
          <div class="brand-name">开奖研究所</div>
          <div class="brand-sub">LOTTO LAB</div>
        </div>
      </div>

      <nav class="nav">
        <router-link
          v-for="item in nav"
          :key="item.path"
          :to="item.path"
          class="nav-item"
          :class="{ active: route.path === item.path }"
        >
          <span class="nav-dot" :style="{ background: item.color }"></span>
          <span class="nav-label">{{ item.label }}</span>
          <span class="nav-key nano">{{ item.key }}</span>
        </router-link>
      </nav>

      <div class="side-foot faint nano">
        后端 :26001 · 前端 :26002<br />
        数据仅供研究，不构成投注建议
      </div>
    </aside>

    <main class="main">
      <header class="topbar">
        <div>
          <h1 class="title">{{ route.meta.title }}</h1>
          <div class="subtitle">{{ route.meta.sub }}</div>
        </div>
        <router-link to="/data" class="status-pill">
          <span class="pulse" :class="{ on: liveOk }"></span>
          <span class="num">{{ statusText }}</span>
        </router-link>
      </header>
      <section class="content">
        <router-view v-slot="{ Component }">
          <transition name="fade" mode="out-in">
            <component :is="Component" />
          </transition>
        </router-view>
      </section>
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { useRoute } from 'vue-router'
import { api } from './api/client'

const route = useRoute()

const nav = [
  { path: '/data', label: '数据', key: '01', color: 'var(--blue)' },
  { path: '/recommend', label: '推荐', key: '02', color: 'var(--gold)' },
  { path: '/analysis', label: '分析', key: '03', color: 'var(--teal)' },
  { path: '/strategy', label: '策略回测', key: '04', color: 'var(--red)' },
  { path: '/test', label: '号码测试', key: '05', color: 'var(--amber)' },
  { path: '/game', label: '模拟投注', key: '06', color: 'var(--ok)' },
]

const status = ref(null)
const liveOk = computed(() => !!status.value && (status.value.ssq?.count > 0 || status.value.dlt?.count > 0))
const statusText = computed(() => {
  if (!status.value) return '连接中…'
  const s = status.value.ssq, d = status.value.dlt
  return `双色球 ${s.count} 期 · 大乐透 ${d.count} 期`
})

let timer = null
async function refresh() {
  try { status.value = await api.dataStatus() } catch (e) { /* 顶部静默 */ }
}
onMounted(() => { refresh(); timer = setInterval(refresh, 15000) })
onBeforeUnmount(() => clearInterval(timer))
</script>

<style scoped>
.shell { display: flex; min-height: 100vh; }
.side {
  width: 230px;
  flex: none;
  display: flex;
  flex-direction: column;
  padding: 22px 16px;
  border-right: 1px solid var(--line);
  background: linear-gradient(180deg, var(--bg-soft), var(--bg));
  position: sticky;
  top: 0;
  height: 100vh;
}
.brand { display: flex; align-items: center; gap: 12px; padding: 0 8px 22px; border-bottom: 1px solid var(--line); }
.brand-balls { display: flex; }
.brand-balls .mini-ball + .mini-ball { margin-left: -6px; }
.mini-ball { width: 30px; height: 30px; border-radius: 50%; display: inline-block; box-shadow: 0 2px 8px rgba(3,7,18,.5); }
.mini-ball.ssq-front { background: radial-gradient(circle at 32% 28%, #fff0, rgba(0,0,0,0) 30%), radial-gradient(circle at 50% 55%, #ff8a8e, #e5484d 60%, #9d1f28); }
.mini-ball.dlt-back { background: radial-gradient(circle at 50% 55%, #4fd6c4, #14b8a6 60%, #0a6f63); }
.brand-name { font-size: 16px; font-weight: 700; letter-spacing: 0.04em; }
.brand-sub { font-family: var(--mono); font-size: 9px; letter-spacing: 0.22em; color: var(--ink-faint); margin-top: 2px; }

.nav { display: flex; flex-direction: column; gap: 4px; margin-top: 18px; }
.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 11px 12px;
  border-radius: var(--radius-sm);
  color: var(--ink-dim);
  transition: background 0.14s ease, color 0.14s ease;
  position: relative;
}
.nav-item:hover { color: var(--ink); background: var(--surface); }
.nav-item.active { color: var(--ink); background: var(--surface-2); box-shadow: inset 2px 0 0 var(--blue); }
.nav-dot { width: 7px; height: 7px; border-radius: 50%; opacity: 0.8; }
.nav-label { font-size: 14px; font-weight: 500; flex: 1; }
.nav-key { font-family: var(--mono); font-size: 10px; }

.side-foot { margin-top: auto; padding: 12px 8px; line-height: 1.7; font-size: 11px; }

.main { flex: 1; min-width: 0; display: flex; flex-direction: column; }
.topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 26px 32px 16px;
  border-bottom: 1px solid var(--line);
}
.title { margin: 0; font-size: 22px; font-weight: 700; letter-spacing: 0.02em; }
.subtitle { margin-top: 4px; color: var(--ink-faint); font-size: 12px; }
.status-pill {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 14px; border: 1px solid var(--line); border-radius: 999px;
  color: var(--ink-dim); font-size: 12px;
}
.pulse { width: 8px; height: 8px; border-radius: 50%; background: var(--ink-faint); }
.pulse.on { background: var(--ok); box-shadow: 0 0 8px var(--ok); }

.content { padding: 24px 32px 48px; flex: 1; }
.nano { font-family: var(--mono); }
.fade-enter-active, .fade-leave-active { transition: opacity 0.18s ease, transform 0.18s ease; }
.fade-enter-from { opacity: 0; transform: translateY(4px); }
.fade-leave-to { opacity: 0; }
</style>