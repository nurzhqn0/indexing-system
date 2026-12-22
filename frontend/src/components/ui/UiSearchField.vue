<script setup>
import { computed, ref } from 'vue';
import { isSubmitEnter } from '../../utils/keys.js';
import IconSearch from '../icons/IconSearch.vue';
import IconX from '../icons/IconX.vue';
import UiButton from './UiButton.vue';

defineOptions({ inheritAttrs: false }); // id, aria-describedby, placeholder ... go to the input

const props = defineProps({
  clearLabel: { type: String, required: true },
  submitLabel: { type: String, required: true }, // visible text of the submit button
  multiline: { type: Boolean, default: false }, // textarea: Enter submits, Shift+Enter = newline
  rows: { type: [Number, String], default: 3 },
  loading: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
  invalid: { type: Boolean, default: false },
});
const emit = defineEmits(['submit']);
const model = defineModel({ type: String, default: '' });
const control = ref(null);
const hasClear = computed(() => !!model.value && !props.disabled);

function submit() {
  if (props.loading) return;
  emit('submit', model.value);
}
function onKeydown(e, multiline) {
  // IME-safe: Enter that commits a composition (isComposing / keyCode 229) is not a submit.
  if (!isSubmitEnter(e, { multiline })) return;
  e.preventDefault();
  submit();
}
function clear() {
  model.value = '';
  control.value?.focus();
}
</script>

<template>
  <div class="ui-search" :class="{ 'is-multiline': multiline }">
    <div class="ui-search__box" :class="{ 'is-invalid': invalid, 'is-disabled': disabled }">
      <span class="ui-search__icon" aria-hidden="true"><IconSearch :size="20" /></span>
      <textarea
        v-if="multiline"
        v-bind="$attrs"
        ref="control"
        v-model="model"
        class="ui-search__control"
        :class="{ 'has-clear': hasClear }"
        :rows="rows"
        :disabled="disabled"
        :aria-invalid="invalid ? 'true' : undefined"
        enterkeyhint="search"
        @keydown="onKeydown($event, true)"
      />
      <input
        v-else
        v-bind="$attrs"
        ref="control"
        v-model="model"
        class="ui-search__control"
        :class="{ 'has-clear': hasClear }"
        type="text"
        :disabled="disabled"
        :aria-invalid="invalid ? 'true' : undefined"
        enterkeyhint="search"
        autocomplete="off"
        @keydown="onKeydown($event, false)"
      />
      <button
        v-if="hasClear"
        type="button"
        class="ui-search__clear"
        :aria-label="clearLabel"
        @click="clear"
      >
        <IconX :size="16" />
      </button>
    </div>
    <UiButton class="ui-search__submit" variant="primary" :loading="loading" :disabled="disabled" @click="submit">
      <template #iconLeft><slot name="submit-icon"><IconSearch :size="20" /></slot></template>
      <span class="ui-search__submit-text">{{ submitLabel }}</span>
    </UiButton>
  </div>
</template>

<style scoped>
.ui-search {
  display: flex;
  gap: var(--space-2);
  align-items: flex-start;
}
.ui-search__box {
  position: relative;
  display: flex;
  flex: 1;
  min-width: 0;
  align-items: center;
  background: var(--color-surface);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--control-radius);
  transition: border-color var(--dur-base) var(--ease-standard);
}
.ui-search__box:hover:not(.is-disabled) {
  border-color: var(--color-fg);
}
.ui-search__box:focus-within {
  outline: var(--focus-ring);
  outline-offset: 0;
  border-color: var(--color-focus);
}
.ui-search__box.is-invalid {
  border-color: var(--color-danger);
}
.ui-search__box.is-disabled {
  background: var(--color-disabled-bg);
  cursor: not-allowed;
}
.ui-search__icon {
  position: absolute;
  top: calc(var(--control-h) / 2);
  left: var(--space-3);
  display: inline-flex;
  color: var(--color-fg-muted);
  pointer-events: none;
  translate: 0 -50%;
}
.ui-search__control {
  display: block;
  flex: 1;
  width: 100%;
  min-width: 0;
  min-height: calc(var(--control-h) - 2 * 1px);
  padding: 0 var(--space-3) 0 var(--space-8);
  background: transparent;
  color: var(--color-fg);
  border: 0;
  border-radius: var(--control-radius);
  outline: none;
  font: inherit;
}
.ui-search__control.has-clear {
  padding-right: var(--space-8);
}
textarea.ui-search__control {
  padding-top: var(--space-2);
  padding-bottom: var(--space-2);
  line-height: var(--leading-base);
  resize: vertical;
}
.ui-search__control::placeholder {
  color: var(--color-placeholder);
  opacity: 1;
}
.ui-search__control:disabled {
  color: var(--color-disabled-fg);
  cursor: not-allowed;
}
.ui-search__clear {
  position: absolute;
  top: calc(var(--control-h) / 2);
  right: var(--space-2);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: var(--control-h-sm);
  height: var(--control-h-sm);
  padding: 0;
  background: transparent;
  color: var(--color-fg-muted);
  border: 0;
  border-radius: var(--radius-full);
  cursor: pointer;
  translate: 0 -50%;
  transition: background-color var(--dur-fast) var(--ease-standard);
}
.ui-search__clear:hover {
  background: var(--color-surface-2);
  color: var(--color-fg);
}
.ui-search__clear:focus-visible {
  outline: var(--focus-ring);
  outline-offset: 0;
}
@media (pointer: coarse) {
  .ui-search__control {
    min-height: var(--touch-min);
  }
  .ui-search__icon {
    top: calc(var(--touch-min) / 2);
  }
  .ui-search__clear {
    top: calc(var(--touch-min) / 2);
    right: 0;
    width: var(--touch-min);
    height: var(--touch-min);
  }
  .ui-search__control.has-clear {
    padding-right: var(--touch-min);
  }
}
/* single line: centre on the box itself (multiline keeps them at the first line) */
.ui-search:not(.is-multiline) .ui-search__clear,
.ui-search:not(.is-multiline) .ui-search__icon {
  top: 50%;
}
/* narrow: the submit button is icon-only (label stays for screen readers) so the query has room */
@media (max-width: 40rem) {
  .ui-search__icon {
    display: none; /* the submit icon says it already; the query gets the room */
  }
  .ui-search__control {
    padding-left: var(--space-3);
  }
  .ui-search .ui-search__submit {
    gap: 0;
    padding: 0;
  }
  .ui-search__submit-text {
    position: absolute;
    width: 1px;
    height: 1px;
    margin: -1px;
    overflow: hidden;
    clip-path: inset(50%);
    white-space: nowrap;
  }
}
</style>
