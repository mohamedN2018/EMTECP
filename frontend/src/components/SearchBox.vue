<script setup>
import { ref, watch, onMounted, onBeforeUnmount, nextTick } from 'vue';
import { useRouter } from 'vue-router';
import { Search, X, Loader2 } from 'lucide-vue-next';
import { storefront } from '@/services/storefront';
import { productImage, onImgError, money } from '@/utils/media';
import { catName } from '@/utils/i18nData';
import { t } from '@/i18n';

const props = defineProps({
  autofocus: { type: Boolean, default: false },
  categories: { type: Array, default: () => [] }
});
const emit = defineEmits(['navigate']);

const router = useRouter();
const q = ref('');
const scope = ref(''); // category to search in
const results = ref([]);
const loading = ref(false);
const open = ref(false);
const root = ref(null);
const inputEl = ref(null);
let timer = null;

const runSearch = async () => {
  const term = q.value.trim();
  if (term.length < 2) {
    results.value = [];
    loading.value = false;
    return;
  }
  loading.value = true;
  open.value = true;
  try {
    const res = await storefront.products({ search: term, page_size: 6, category: scope.value || undefined });
    results.value = res.data?.results || res.data || [];
  } catch {
    results.value = [];
  } finally {
    loading.value = false;
  }
};

watch([q, scope], () => {
  clearTimeout(timer);
  open.value = true;
  timer = setTimeout(runSearch, 300);
});

const close = () => (open.value = false);

const submit = () => {
  const term = q.value.trim();
  if (!term && !scope.value) return;
  close();
  emit('navigate');
  router.push({ name: 'products', query: { search: term || undefined, category: scope.value || undefined } });
};

const goProduct = () => {
  close();
  emit('navigate');
};

const clear = () => {
  q.value = '';
  results.value = [];
  inputEl.value?.focus();
};

const onDocPointer = (e) => {
  if (root.value && !root.value.contains(e.target)) open.value = false;
};

onMounted(() => {
  document.addEventListener('mousedown', onDocPointer);
  if (props.autofocus) nextTick(() => inputEl.value?.focus());
});
onBeforeUnmount(() => {
  clearTimeout(timer);
  document.removeEventListener('mousedown', onDocPointer);
});
</script>

<template>
  <div ref="root" class="relative w-full">
    <form class="flex h-11 w-full items-stretch overflow-hidden rounded-lg bg-white dark:ring-1 dark:ring-white/25 focus-within:ring-2 focus-within:ring-primary-500" role="search" @submit.prevent="submit">
      <select v-if="categories.length" v-model="scope" class="hidden max-w-[9.5rem] shrink-0 border-e border-slate-200 bg-lightbg px-3 text-[13px] text-ink outline-none lg:block" :aria-label="t('nav.categories')">
        <option value="">{{ t('market.allCategories') }}</option>
        <option v-for="c in categories" :key="c.name" :value="c.name">{{ catName(c) }}</option>
      </select>
      <input
        ref="inputEl"
        v-model="q"
        type="search"
        :placeholder="t('nav.searchPlaceholder')"
        :aria-label="t('nav.searchPlaceholder')"
        class="search-input min-w-0 flex-1 border-0 bg-transparent px-4 text-base text-ink placeholder:text-slate-500 focus:outline-none lg:text-sm"
        @focus="open = true"
      />
      <button v-if="q" type="button" class="grid w-9 shrink-0 place-items-center text-slate-500 hover:text-ink" :aria-label="t('common.close')" @click="clear"><X class="h-4 w-4" /></button>
      <button type="submit" class="grid w-12 shrink-0 place-items-center bg-primary-600 text-white hover:bg-secondary-600 lg:w-14" :aria-label="t('common.search')"><Search class="h-5 w-5" /></button>
    </form>

    <!-- Live results -->
    <div
      v-if="open && q.trim().length >= 2"
      class="absolute inset-x-0 top-full z-[110] mt-2 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-pop dark:border-slate-700 dark:bg-slate-800"
    >
      <div v-if="loading" class="flex items-center justify-center gap-2 py-6 text-sm text-muted">
        <Loader2 class="h-4 w-4 animate-spin" /> {{ t('common.loading') }}
      </div>
      <template v-else-if="results.length">
        <ul class="max-h-[70vh] overflow-y-auto">
          <li v-for="p in results" :key="p.id">
            <RouterLink
              :to="{ name: 'product', params: { id: p.id } }"
              class="flex items-center gap-3 border-b border-slate-50 px-3 py-2.5 transition last:border-0 hover:bg-lightbg dark:border-slate-700/60"
              @click="goProduct"
            >
              <img :src="productImage(p)" :alt="p.name" class="h-12 w-12 shrink-0 rounded-lg border border-slate-100 object-cover dark:border-slate-700" @error="onImgError" />
              <div class="min-w-0 flex-1">
                <p class="clamp-1 text-sm font-medium text-ink">{{ p.name }}</p>
                <p class="clamp-1 text-xs text-muted">{{ p.store_name || p.store_slug }}</p>
              </div>
              <span class="shrink-0 text-sm font-bold text-primary-600">{{ money(p.price, p.currency) }}</span>
            </RouterLink>
          </li>
        </ul>
        <button class="block w-full bg-lightbg px-3 py-2.5 text-center text-sm font-semibold text-primary-600 hover:underline" @click="submit">
          {{ t('nav.seeAllResults', { q: q.trim() }) }}
        </button>
      </template>
      <div v-else class="py-6 text-center text-sm text-muted">{{ t('nav.noSearchResults') }}</div>
    </div>
  </div>
</template>

<style scoped>
/* We draw our own clear button. */
.search-input::-webkit-search-cancel-button {
  display: none;
}
</style>
