<script setup>
// First focusable element. A real "#main" href would change the hash route, so the click is
// intercepted and focus is moved to <main id="main" tabindex="-1"> instead.
defineProps({ label: { type: String, required: true }, targetId: { type: String, default: 'main' } });

function go(e, id) {
  e.preventDefault();
  document.getElementById(id)?.focus();
}
</script>

<template>
  <a class="skip-link" :href="`#${targetId}`" @click="go($event, targetId)">{{ label }}</a>
</template>
