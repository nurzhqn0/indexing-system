<script setup>
import Icon from './Icon.vue';
defineProps({
  size: { type: [Number, String], default: 24 },
  title: { type: String, default: '' },
});
</script>

<template>
  <Icon :size="size" :title="title">
    <path d="M7.9 20A9 9 0 1 0 4 16.1L2 22Z" />
  </Icon>
</template>
