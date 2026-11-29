<script setup>
import Icon from './Icon.vue';
defineProps({
  size: { type: [Number, String], default: 24 },
  title: { type: String, default: '' },
});
</script>

<template>
  <Icon :size="size" :title="title">
    <rect width="14" height="14" x="8" y="8" rx="2" ry="2" /><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2" />
  </Icon>
</template>
