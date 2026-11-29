<script setup>
import Icon from './Icon.vue';
defineProps({
  size: { type: [Number, String], default: 24 },
  title: { type: String, default: '' },
});
</script>

<template>
  <Icon :size="size" :title="title">
    <circle cx="12" cy="12" r="10" /><path d="M12 2a14.5 14.5 0 0 0 0 20 14.5 14.5 0 0 0 0-20" /><path d="M2 12h20" />
  </Icon>
</template>
