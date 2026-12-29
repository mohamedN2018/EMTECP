<script setup>
import { ref, watch, onMounted, onBeforeUnmount } from 'vue';
import { Search } from 'lucide-vue-next';
import PageHero from '@/components/ui/PageHero.vue';
import EmptyState from '@/components/ui/EmptyState.vue';
import Pagination from '@/components/ui/Pagination.vue';
import StoreCard from '@/components/StoreCard.vue';
import { storefront } from '@/services/storefront';
import { usePaginated } from '@/composables/usePaginated';
import { TYPES } from '@/utils/storeTypes';

const term = ref('');
const type = ref('');
const verified = ref(false);
let timer = null;

const { items, page, total, totalPages, loading, load } = usePaginated((params) => storefront.stores(params));

const refresh = () => {
  const params = {};
  if (term.value.trim()) params.search = term.value.trim();
  if (type.value) params.type = type.value;
  if (verified.value) params.verified = 1;
  return load(params);
};
const restart = () => {
  page.value = 1;
  refresh();
};
const changePage = (n) => {
  page.value = n;
  refresh();
  window.scrollTo({ top: 0, behavior: 'smooth' });
};
watch([type, verified], restart);
watch(term, () => {
  clearTimeout(timer);
  timer = setTimeout(restart, 300);
});
onMounted(refresh);
onBeforeUnmount(() => clearTimeout(timer));
</script>

<template>
  <div>
    <PageHero :title="$t('stores.title')" :subtitle="$t('market.storesText')" :items="[{ label: $t('stores.title') }]" />
    <div class="container pt-8">
      <div class="mb-7 flex flex-wrap items-center gap-3">
        <div class="relative w-full sm:w-72">
          <Search class="pointer-events-none absolute start-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" />
          <input v-model="term" type="search" class="input ps-9" :placeholder="$t('market.searchStores')" :aria-label="$t('market.searchStores')" />
        </div>
        <select v-model="type" class="input w-auto" :aria-label="$t('market.allTypes')">
          <option value="">{{ $t('market.allTypes') }}</option>
          <option v-for="k in TYPES" :key="k" :value="k">{{ $t(`market.types.${k}`) }}</option>
        </select>
        <label class="flex items-center gap-2 text-sm text-ink"><input v-model="verified" type="checkbox" class="h-4 w-4 accent-primary-600" /> {{ $t('market.verifiedOnly') }}</label>
      </div>

      <div v-if="loading" class="grid gap-5 sm:grid-cols-2 lg:grid-cols-3"><div v-for="n in 6" :key="n" class="skeleton h-56 rounded-2xl"></div></div>
      <template v-else-if="items.length">
        <div class="grid gap-5 sm:grid-cols-2 lg:grid-cols-3"><StoreCard v-for="s in items" :key="s.id" :store="s" /></div>
        <div v-if="totalPages > 1" class="mt-8"><Pagination :page="page" :page-size="20" :total="total" @update:page="changePage" /></div>
      </template>
      <EmptyState v-else :title="$t('market.noStoresFound')" :message="$t('market.noStoresFoundMsg')" />
    </div>
  </div>
</template>
