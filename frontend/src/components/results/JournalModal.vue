<script setup>
import { computed } from 'vue';
import { UiModal, UiBadge, UiButton } from '../ui/index.js';
import { IconBookOpen, IconFileText, IconCheck } from '../icons/index.js';
import { safeUrl } from '../../utils/links.js';
import { isRemoved } from '../../utils/searchEngine.js';

const props = defineProps({
  t: { type: Object, required: true },
  journal: { type: Object, default: null },
});
defineEmits(['close', 'check-status']);

const dash = '—';
const removed = computed(() => !!props.journal && isRemoved(props.journal));
const website = computed(() => safeUrl(props.journal?.website));
const issns = computed(() => (props.journal?.issns?.length ? props.journal.issns.join(' / ') : dash));
</script>

<template>
  <UiModal :open="!!journal" :title="journal ? journal.title : ''" :close-label="t.close" @update:open="(v) => !v && $emit('close')">
    <template v-if="journal">
      <p v-if="journal.alt_title" class="jm__alt">{{ journal.alt_title }}</p>
      <div class="jm__badges">
        <UiBadge :tone="removed ? 'warning' : 'success'">{{ removed ? t.jStatusRemoved : t.jStatusActive }}</UiBadge>
        <UiBadge tone="info"><template #icon><IconBookOpen :size="16" /></template>{{ t.jLevelN.replace('{n}', journal.level) }}</UiBadge>
        <UiBadge v-if="journal.is_itcs"><template #icon><IconFileText :size="16" /></template>{{ t.jItcs }}</UiBadge>
      </div>

      <dl class="jm__kv">
        <dt>{{ t.issnLabel }}</dt>
        <dd>{{ issns }}</dd>
        <dt>{{ t.publisherLabel }}</dt>
        <dd>{{ journal.publisher || dash }}</dd>
        <dt>{{ t.websiteLabel }}</dt>
        <dd>
          <a v-if="website" :href="website" target="_blank" rel="noopener noreferrer">{{ website }}<span class="visually-hidden"> {{ t.resNewTab }}</span></a>
          <template v-else>{{ dash }}</template>
        </dd>
        <dt>{{ t.subjectAreaLabel }}</dt>
        <dd>{{ journal.subject || dash }}</dd>
        <dt>{{ t.sourceDoc }}</dt>
        <dd>{{ t.sourceDocValue }}</dd>
      </dl>

      <h3 class="jm__h">{{ t.historyTitle }}</h3>
      <ol class="jm__timeline">
        <li v-if="!removed">
          <IconCheck :size="16" class="jm__dot" />
          <div><strong>15.09.2026</strong><span>{{ t.tlEdition.replace('{level}', journal.level) }}</span></div>
        </li>
        <li v-if="journal.order || journal.inclusion">
          <IconCheck :size="16" class="jm__dot" />
          <div><strong>{{ t.tlInclusion }}</strong><span>{{ [journal.inclusion, journal.order].filter(Boolean).join(' · ') }}</span></div>
        </li>
      </ol>
    </template>
    <template #footer>
      <UiButton variant="secondary" @click="$emit('check-status', journal?.title)">{{ t.statusTab }}</UiButton>
    </template>
  </UiModal>
</template>

<style scoped>
.jm__alt {
  margin: 0 0 var(--space-3);
  color: var(--color-fg-muted);
}
.jm__badges {
  display: flex;
  flex-wrap: wrap;
  gap: var(--space-2);
}
.jm__kv {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: var(--space-1) var(--space-4);
  margin: var(--space-4) 0;
}
.jm__kv dt {
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
}
.jm__kv dd {
  margin: 0 0 var(--space-2);
  overflow-wrap: anywhere;
}
@media (min-width: 40rem) {
  .jm__kv {
    grid-template-columns: 10rem minmax(0, 1fr);
  }
  .jm__kv dd {
    margin: 0;
  }
}
.jm__h {
  margin: var(--space-4) 0 var(--space-2);
  font-size: var(--text-lg);
}
.jm__timeline {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
  margin: 0;
  padding: 0;
  list-style: none;
}
.jm__timeline li {
  display: flex;
  gap: var(--space-2);
}
.jm__timeline div {
  display: flex;
  flex-direction: column;
  font-size: var(--text-sm);
}
.jm__timeline span {
  color: var(--color-fg-muted);
}
.jm__dot {
  flex: none;
  margin-top: var(--space-1);
  color: var(--color-success);
}
</style>
