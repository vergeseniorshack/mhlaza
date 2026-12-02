<template>
  <div class="ngrid">
    <button
      v-for="n in nums"
      :key="n"
      type="button"
      class="cell"
      :class="{ on: modelValue.includes(n) }"
      :style="{ '--tint': color }"
      @click="toggle(n)"
    >{{ pad(n) }}</button>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { pad } from '../gameMeta'

const props = defineProps({
  min: { type: Number, required: true },
  max: { type: Number, required: true },
  modelValue: { type: Array, default: () => [] },
  color: { type: String, default: 'var(--blue)' },
})
const emit = defineEmits(['update:modelValue'])

const nums = computed(() => Array.from({ length: props.max - props.min + 1 }, (_, i) => props.min + i))

function toggle(n) {
  const cur = [...props.modelValue]
  const i = cur.indexOf(n)
  if (i >= 0) cur.splice(i, 1)
  else cur.push(n)
  emit('update:modelValue', cur.sort((a, b) => a - b))
}
</script>

<style scoped>
.ngrid { display: flex; flex-wrap: wrap; gap: 8px; }
.cell {
  width: 40px;
  height: 40px;
  border-radius: 50%;
  border: 1px solid var(--line-strong);
  background: var(--surface);
  color: var(--ink-dim);
  font-family: var(--mono);
  font-size: 13px;
  cursor: pointer;
  transition: transform 0.08s ease, background 0.12s ease, color 0.12s ease, border-color 0.12s ease;
}
.cell:hover { transform: translateY(-2px); border-color: var(--tint); color: var(--ink); }
.cell.on {
  background: var(--tint);
  color: #fff;
  border-color: var(--tint);
  box-shadow: 0 0 0 3px color-mix(in srgb, var(--tint) 22%, transparent);
  font-weight: 700;
}
</style>