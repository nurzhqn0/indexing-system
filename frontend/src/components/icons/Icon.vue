<script setup>
// Base wrapper for the Lucide-style icons. Decorative by default (aria-hidden);
// pass `title` to make it an accessible image.
defineProps({
  size: { type: [Number, String], default: 24 },
  title: { type: String, default: '' },
});
</script>

<template>
  <svg
    xmlns="http://www.w3.org/2000/svg"
    :width="size"
    :height="size"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    stroke-width="1.75"
    stroke-linecap="round"
    stroke-linejoin="round"
    focusable="false"
    :aria-hidden="title ? undefined : 'true'"
    :role="title ? 'img' : undefined"
  >
    <title v-if="title">{{ title }}</title>
    <slot />
  </svg>
</template>
