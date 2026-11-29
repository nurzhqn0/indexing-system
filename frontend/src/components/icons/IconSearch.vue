<script setup>
import Icon from './Icon.vue';
defineProps({
  size: { type: [Number, String], default: 24 },
  title: { type: String, default: '' },
});
</script>

<template>
  <Icon :size="size" :title="title">
    <circle cx="11" cy="11" r="8" /><path d="m21 21-4.3-4.3" />
  </Icon>
</template>
