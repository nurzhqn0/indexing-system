<script setup>
import Icon from './Icon.vue';
defineProps({
  size: { type: [Number, String], default: 24 },
  title: { type: String, default: '' },
});
</script>

<template>
  <Icon :size="size" :title="title">
    <rect width="20" height="14" x="2" y="3" rx="2" /><path d="M8 21h8" /><path d="M12 17v4" />
  </Icon>
</template>
