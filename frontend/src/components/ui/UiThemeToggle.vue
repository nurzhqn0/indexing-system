<script setup>
import { computed, ref } from 'vue';
import { getTheme, setTheme } from '../../utils/theme.js';
import { IconSun, IconMoon, IconMonitor } from '../icons/index.js';
import UiSegmented from './UiSegmented.vue';

const props = defineProps({
  label: { type: String, required: true }, // aria-label of the group
  lightLabel: { type: String, required: true },
  darkLabel: { type: String, required: true },
  systemLabel: { type: String, required: true },
  compact: { type: Boolean, default: false },
  fill: { type: Boolean, default: false }, // narrow screens: as UiSegmented
});
const theme = ref(getTheme());
const options = computed(() => [
  { value: 'light', label: props.lightLabel, icon: IconSun },
  { value: 'dark', label: props.darkLabel, icon: IconMoon },
  { value: 'system', label: props.systemLabel, icon: IconMonitor },
]);

function onUpdate(v) {
  theme.value = setTheme(v);
}
</script>

<template>
  <UiSegmented :model-value="theme" :options="options" :label="label" :compact="compact" :fill="fill" @update:model-value="onUpdate" />
</template>
