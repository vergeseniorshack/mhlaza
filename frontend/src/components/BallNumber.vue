<template>
  <span class="ball" :class="[game + '-' + zone]" :style="{ width: size + 'px', height: size + 'px', minWidth: size + 'px', fontSize: Math.round(size * 0.44) + 'px' }" :title="title">{{ pad(n) }}</span>
</template>

<script setup>
import { pad } from '../gameMeta'

const props = defineProps({
  n: { type: Number, required: true },
  game: { type: String, required: true },   // 'ssq' | 'dlt'
  zone: { type: String, required: true },   // 'front' | 'back'
  size: { type: Number, default: 30 },
})

const title = `${props.zone === 'front' ? (props.game === 'ssq' ? '红球' : '前区') : (props.game === 'ssq' ? '蓝球' : '后区')} ${pad(props.n)}`
</script>

<style>
.ball {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  font-family: var(--mono);
  font-weight: 700;
  color: #fff;
  line-height: 1;
  padding: 0;
  text-shadow: 0 1px 2px rgba(0, 0, 0, 0.5);
  box-shadow: 0 2px 6px rgba(3, 7, 18, 0.45), inset 0 -3px 6px rgba(0, 0, 0, 0.3), inset 0 2px 3px rgba(255, 255, 255, 0.25);
  user-select: none;
}
.ball.ssq-front {
  background: radial-gradient(circle at 32% 28%, rgba(255,255,255,0.95), rgba(255,255,255,0) 40%),
    radial-gradient(circle at 50% 55%, #ff8a8e, #e5484d 55%, #9d1f28);
}
.ball.ssq-back {
  background: radial-gradient(circle at 32% 28%, rgba(255,255,255,0.95), rgba(255,255,255,0) 40%),
    radial-gradient(circle at 50% 55%, #6aa5ff, #2e7cf6 55%, #17439c);
}
.ball.dlt-front {
  background: radial-gradient(circle at 32% 28%, rgba(255,255,255,0.95), rgba(255,255,255,0) 40%),
    radial-gradient(circle at 50% 55%, #ffc95c, #f5a524 55%, #9c5f05);
}
.ball.dlt-back {
  background: radial-gradient(circle at 32% 28%, rgba(255,255,255,0.95), rgba(255,255,255,0) 40%),
    radial-gradient(circle at 50% 55%, #4fd6c4, #14b8a6 55%, #0a6f63);
}
</style>