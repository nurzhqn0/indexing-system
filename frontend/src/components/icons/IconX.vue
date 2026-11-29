<script setup>
import Icon from './Icon.vue';
defineProps({
  size: { type: [Number, String], default: 24 },
  title: { type: String, default: '' },
});
</script>

<template>
  <Icon :size="size" :title="title">
    <path d="M18 6 6 18" /><path d="m6 6 12 12" />
  </Icon>
</template>
