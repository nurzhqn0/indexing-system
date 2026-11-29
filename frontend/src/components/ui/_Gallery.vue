<script setup>
// Dev-only component gallery (#/_ui). Not part of the production build (see App.vue guard).
// It opts in to the design-system look (class "ds" on <html>) only while mounted.
import { onBeforeUnmount, onMounted, ref } from 'vue';
import {
  UiButton, UiField, UiInput, UiTextarea, UiSelect, UiSearchField, UiSegmented, UiCheckbox,
  UiBadge, UiChip, UiChipList, UiCard, UiSkeleton, UiEmptyState, UiAlert, UiPagination, UiTabs,
  UiTooltip, UiModal, UiLiveRegion, UiThemeToggle, UiHighlight,
} from './index.js';
import { IconSearch, IconFileText, IconInfo, IconUsers, IconBookOpen } from '../icons/index.js';

let addedDs = false;
onMounted(() => {
  const root = document.documentElement;
  if (!root.classList.contains('ds')) {
    root.classList.add('ds');
    addedDs = true;
  }
});
onBeforeUnmount(() => {
  if (addedDs) document.documentElement.classList.remove('ds');
});

const text = ref('');
const textInvalid = ref('x');
const area = ref('');
const sel = ref('b');
const q = ref('машиналық оқыту әдістері');
const q2 = ref('');
const lastSubmit = ref('');
const scope = ref('articles');
const lang = ref('kk');
const check = ref(true);
const check2 = ref(false);
const tab = ref('one');
const page = ref(5);
const modalOpen = ref(false);
const sheetOpen = ref(false);
const loading = ref(false);
const live = ref('');
const footerClicks = ref(0);
const liveKey = ref(0);
const focusTarget = ref(null);
const chips = ref(['Machine learning', 'Қазақстан', 'Нейрондық желілер', 'OJS', 'Search', 'Ranking', 'Embeddings']);
const terms = ['қазақ', 'learning', 'f(x)'];

const scopeOptions = [
  { value: 'articles', label: 'Articles', icon: IconFileText },
  { value: 'journals', label: 'Journals', icon: IconBookOpen },
  { value: 'authors', label: 'Authors', icon: IconUsers },
];
const langOptions = [
  { value: 'kk', label: 'KK' },
  { value: 'ru', label: 'RU' },
  { value: 'en', label: 'EN' },
];
const tabs = [
  { value: 'one', label: 'Abstract' },
  { value: 'two', label: 'Authors', icon: IconUsers },
  { value: 'three', label: 'References' },
];

function fakeLoad() {
  loading.value = true;
  setTimeout(() => (loading.value = false), 2000);
}
function removeChip(c) {
  chips.value = chips.value.filter((x) => x !== c);
}
function announce() {
  live.value = '120 results';
  liveKey.value += 1; // same text again: the key makes it announce again
}
</script>

<template>
  <div class="ds-scope">
    <UiLiveRegion :message="live" :announce-key="liveKey" />
    <header class="g-head">
      <div>
        <h1>UI gallery (dev only)</h1>
        <p class="g-note">
          Every component in every state. Tab through everything. Inputs sit on the surface colour, never on a
          surface-2 fill. One primary (amber) button per screen is a guideline: the gallery shows several only to
          display the variant.
        </p>
      </div>
      <UiThemeToggle label="Theme" light-label="Light" dark-label="Dark" system-label="System" />
    </header>

    <section class="g-sec">
      <h2>Button</h2>
      <div class="g-row">
        <UiButton variant="primary">Primary</UiButton>
        <UiButton>Secondary</UiButton>
        <UiButton variant="ghost">Ghost</UiButton>
        <UiButton variant="danger">Danger</UiButton>
        <UiButton variant="primary" size="sm">Small</UiButton>
        <UiButton href="#/_ui">As link</UiButton>
      </div>
      <div class="g-row">
        <UiButton variant="primary" disabled>Primary disabled</UiButton>
        <UiButton disabled>Secondary disabled</UiButton>
        <UiButton variant="ghost" disabled>Ghost disabled</UiButton>
        <UiButton variant="danger" disabled>Danger disabled</UiButton>
        <UiButton href="#/_ui" disabled>Link disabled</UiButton>
      </div>
      <div class="g-row">
        <UiButton variant="primary" loading>Loading</UiButton>
        <UiButton :loading="loading" @click="fakeLoad">Click to load 2s</UiButton>
        <UiButton><template #iconLeft><IconSearch :size="20" /></template>Icon left</UiButton>
        <UiButton><template #iconRight><IconInfo :size="20" /></template>Icon right</UiButton>
      </div>
      <div class="g-band">
        <span>On a primary-filled band (focus ring uses the on-primary colour):</span>
        <UiButton variant="ghost">Ghost on band</UiButton>
      </div>
    </section>

    <section class="g-sec">
      <h2>Field, input, textarea, select</h2>
      <div class="g-grid">
        <UiField v-slot="f" label="Default" hint="Hint text under the field">
          <UiInput v-bind="f" v-model="text" placeholder="Placeholder" />
        </UiField>
        <UiField v-slot="f" label="Invalid (not announced)" error="This value is not valid">
          <UiInput v-bind="f" v-model="textInvalid" />
        </UiField>
        <UiField v-slot="f" label="Invalid (announced after submit)" error="Required" announce>
          <UiInput v-bind="f" model-value="" />
        </UiField>
        <UiField v-slot="f" label="Disabled">
          <UiInput v-bind="f" model-value="Disabled value" disabled />
        </UiField>
        <UiField v-slot="f" label="Textarea with counter" hint="Max 120 characters">
          <UiTextarea v-bind="f" v-model="area" :maxlength="120" placeholder="Placeholder" />
        </UiField>
        <UiField v-slot="f" label="Textarea invalid" error="Too short">
          <UiTextarea v-bind="f" model-value="a" />
        </UiField>
        <UiField v-slot="f" label="Select">
          <UiSelect v-bind="f" v-model="sel">
            <option value="a">Option A</option>
            <option value="b">Option B</option>
            <option value="c">Option C</option>
          </UiSelect>
        </UiField>
        <UiField v-slot="f" label="Select invalid" error="Pick another">
          <UiSelect v-bind="f" model-value="a"><option value="a">Option A</option></UiSelect>
        </UiField>
        <UiField v-slot="f" label="Select disabled">
          <UiSelect v-bind="f" model-value="a" disabled><option value="a">Option A</option></UiSelect>
        </UiField>
      </div>
      <div class="g-row">
        <UiButton variant="ghost" @click="focusTarget?.focus()">Focus the demo input</UiButton>
        <input ref="focusTarget" class="g-focus" aria-label="Focus demo" placeholder="Native input for focus demo" />
      </div>
    </section>

    <section class="g-sec">
      <h2>Search field (IME-safe Enter)</h2>
      <div class="g-stack">
        <UiSearchField
          v-model="q"
          aria-label="Search"
          placeholder="Search articles"
          clear-label="Clear"
          submit-label="Search"
          @submit="lastSubmit = $event"
        />
        <UiSearchField
          v-model="q2"
          aria-label="Ask"
          placeholder="Multiline: Enter submits, Shift+Enter newline"
          clear-label="Clear"
          submit-label="Ask"
          multiline
          @submit="lastSubmit = $event"
        />
        <UiSearchField model-value="Invalid" aria-label="Invalid" clear-label="Clear" submit-label="Search" invalid />
        <UiSearchField model-value="" aria-label="Disabled" clear-label="Clear" submit-label="Search" placeholder="Disabled" disabled />
        <p class="g-note">Last submit: {{ lastSubmit || '(none)' }}. Test IME: type with a Kazakh or Japanese IME and commit with Enter; nothing should submit.</p>
      </div>
    </section>

    <section class="g-sec">
      <h2>Segmented, checkbox, theme toggle</h2>
      <div class="g-row">
        <UiSegmented v-model="scope" :options="scopeOptions" label="Scope" fill />
        <UiSegmented v-model="lang" :options="langOptions" label="Language" />
        <UiSegmented v-model="scope" :options="scopeOptions" label="Scope, compact" compact />
        <UiThemeToggle label="Theme, compact" light-label="Light" dark-label="Dark" system-label="System" compact />
      </div>
      <div class="g-row">
        <UiCheckbox v-model="check">Checked option</UiCheckbox>
        <UiCheckbox v-model="check2">Unchecked option</UiCheckbox>
        <UiCheckbox :model-value="false" indeterminate>Indeterminate</UiCheckbox>
        <UiCheckbox :model-value="true" disabled>Disabled checked</UiCheckbox>
        <UiCheckbox :model-value="false" disabled>Disabled</UiCheckbox>
      </div>
    </section>

    <section class="g-sec">
      <h2>Badge, chip, highlight</h2>
      <div class="g-row">
        <UiBadge>Neutral</UiBadge>
        <UiBadge tone="info">Info</UiBadge>
        <UiBadge tone="success">Success</UiBadge>
        <UiBadge tone="warning">Warning</UiBadge>
        <UiBadge tone="danger">Danger</UiBadge>
        <UiBadge tone="info"><template #icon><IconSearch :size="16" /></template>Custom icon</UiBadge>
      </div>
      <div class="g-row">
        <UiChip>Static</UiChip>
        <UiChip href="#/_ui">Link chip</UiChip>
        <UiChip button>Button chip</UiChip>
        <UiChip removable remove-label="Remove Removable">Removable</UiChip>
      </div>
      <UiChipList :items="chips" :max="3" more-label="more keywords" less-label="Show fewer" label="Keywords">
        <template #default="{ item }">
          <UiChip removable :remove-label="`Remove ${item}`" @remove="removeChip(item)">{{ item }}</UiChip>
        </template>
      </UiChipList>
      <p>
        <UiHighlight text="Қазақстандағы machine learning: f(x) = a.b, Қазақ тілі" :terms="terms" />
      </p>
    </section>

    <section class="g-sec">
      <h2>Card</h2>
      <div class="g-grid">
        <UiCard as="article">
          <template #header><strong>Static card with header and footer</strong></template>
          Body text of a card on the surface colour.
          <template #footer>Footer text</template>
        </UiCard>
        <UiCard as="article" interactive>
          <template #header><strong>Interactive card</strong></template>
          Whole card is clickable through a stretched link; Tab shows one ring around the card.
          <template #link><a href="#/_ui">Open the article</a></template>
          <template #footer>
            <UiButton size="sm" data-test="card-footer-btn" @click="footerClicks += 1">Footer button ({{ footerClicks }})</UiButton>
          </template>
        </UiCard>
      </div>
    </section>

    <section class="g-sec">
      <h2>Skeleton (wrap the loading area in aria-busy="true")</h2>
      <div class="g-grid">
        <div aria-busy="true"><UiSkeleton :lines="4" /></div>
        <div aria-busy="true"><UiSkeleton height="6rem" /></div>
      </div>
    </section>

    <section class="g-sec">
      <h2>Empty state and alerts</h2>
      <UiEmptyState title="Nothing found" description="Try fewer words or another spelling.">
        <template #icon><IconSearch :size="24" /></template>
        <template #action><UiButton>Reset filters</UiButton></template>
      </UiEmptyState>
      <div class="g-stack">
        <UiAlert tone="info" title="Info (role=status)">A neutral message.</UiAlert>
        <UiAlert tone="success" title="Success (role=status)">Saved.</UiAlert>
        <UiAlert tone="warning" title="Warning (role=status)">Results may be incomplete.</UiAlert>
        <UiAlert tone="danger" title="Error (role=alert)">
          The server did not answer.
          <template #retry><UiButton size="sm">Retry</UiButton></template>
        </UiAlert>
      </div>
    </section>

    <section class="g-sec">
      <h2>Pagination</h2>
      <UiPagination v-model:page="page" :pages="20" label="Results pages" prev-label="Previous page" next-label="Next page" page-label="Page" of-label="of" />
      <p class="g-note">Page {{ page }} of 20</p>
      <UiPagination :page="1" :pages="3" label="Few pages" prev-label="Previous page" next-label="Next page" page-label="Page" of-label="of" />
    </section>

    <section class="g-sec">
      <h2>Tabs</h2>
      <UiTabs v-model="tab" :tabs="tabs" label="Article sections">
        <template #panel-one>Abstract panel. Arrow keys, Home and End move between tabs.</template>
        <template #panel-two>Authors panel.</template>
        <template #panel-three>References panel.</template>
      </UiTabs>
    </section>

    <section class="g-sec">
      <h2>Tooltip, live region, modal</h2>
      <div class="g-row g-tip-row">
        <UiTooltip text="Tooltips add detail; essential info lives in the page" align="start">
          <template #default="{ describedby }">
            <UiButton :aria-describedby="describedby">Hover or focus me</UiButton>
          </template>
        </UiTooltip>
        <UiButton @click="announce">Announce a result count (live region)</UiButton>
        <span class="g-note">Live region says: {{ live || '(nothing yet)' }}</span>
      </div>
      <div class="g-row">
        <UiButton @click="modalOpen = true">Open modal</UiButton>
        <UiButton @click="sheetOpen = true">Open bottom sheet</UiButton>
      </div>
      <UiModal v-model:open="modalOpen" title="Modal title" close-label="Close dialog">
        <p>Focus is trapped, Esc and the overlay close it, the page behind does not scroll.</p>
        <UiField v-slot="f" label="A field inside">
          <UiInput v-bind="f" v-model="text" />
        </UiField>
        <template #footer>
          <UiButton variant="ghost" @click="modalOpen = false">Cancel</UiButton>
          <UiButton variant="primary" @click="modalOpen = false">Confirm</UiButton>
        </template>
      </UiModal>
      <UiModal v-model:open="sheetOpen" title="Filters" close-label="Close filters" placement="bottom">
        <UiCheckbox v-model="check">Option one</UiCheckbox>
        <UiCheckbox v-model="check2">Option two</UiCheckbox>
      </UiModal>
    </section>
  </div>
</template>

<style scoped>
.ds-scope {
  min-height: 100vh;
  padding: var(--space-6);
  background: var(--color-bg);
  color: var(--color-fg);
  font-family: var(--font-sans);
  font-size: var(--text-base);
  line-height: var(--leading-base);
}
:global(html.ds body) {
  padding: 0;
}
.g-head {
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: var(--space-4);
  max-width: var(--content-max);
  margin: 0 auto var(--space-6);
}
.g-sec {
  max-width: var(--content-max);
  margin: 0 auto var(--space-7);
  padding-top: var(--space-4);
  border-top: 1px solid var(--color-border);
}
.g-note {
  margin: 0;
  color: var(--color-fg-muted);
  font-size: var(--text-sm);
  line-height: var(--leading-sm);
}
.g-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
  margin-bottom: var(--space-4);
}
.g-stack {
  display: flex;
  flex-direction: column;
  gap: var(--space-3);
}
.g-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(16rem, 1fr));
  gap: var(--space-4);
  margin-bottom: var(--space-4);
}
.g-band {
  --ui-focus: var(--color-focus-on-primary);
  --ui-fg: var(--color-on-primary);
  --ui-hover-bg: var(--color-primary-hover);
  --ui-active-bg: var(--color-primary-active);
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: var(--space-3);
  padding: var(--space-3) var(--space-4);
  background: var(--color-primary);
  color: var(--color-on-primary);
  border-radius: var(--control-radius);
}
.g-tip-row {
  padding-top: var(--space-8);
}
.g-focus {
  min-height: var(--control-h);
  padding: 0 var(--control-px);
  background: var(--color-surface);
  color: var(--color-fg);
  border: 1px solid var(--color-border-strong);
  border-radius: var(--control-radius);
  font: inherit;
}
</style>
