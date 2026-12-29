<script setup>
import { ref, reactive, computed, watch, onMounted } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import { SlidersHorizontal, X } from 'lucide-vue-next';
import ProductCard from '@/components/ProductCard.vue';
import ProductSkeleton from '@/components/ProductSkeleton.vue';
import EmptyState from '@/components/ui/EmptyState.vue';
import Pagination from '@/components/ui/Pagination.vue';
import PageHero from '@/components/ui/PageHero.vue';
import { storefront } from '@/services/storefront';
import { usePaginated } from '@/composables/usePaginated';
import { useAddToCart } from '@/composables/useAddToCart';
import { catName } from '@/utils/i18nData';
import { setSeo } from '@/utils/seo';
import { t } from '@/i18n';

const PAGE_SIZE = 20;
const FILTERS = ['search', 'category', 'type', 'store', 'on_sale', 'in_stock', 'verified', 'min_price', 'max_price'];

const route = useRoute();
const router = useRouter();
const { add, adding } = useAddToCart();

const categories = ref([]);
const showAllCats = ref(false);
const panel = ref(false);
const storeName = ref('');
const price = reactive({ min: '', max: '' });

const { items, page, total, totalPages, loading, load } = usePaginated((params) => storefront.products(params), { pageSize: PAGE_SIZE });

const q = computed(() => route.query);
const sort = computed(() => q.value.sort || 'newest');
const activeCategory = computed(() => categories.value.find((c) => c.name === q.value.category));
const visibleCats = computed(() => {
  const sorted = [...categories.value].sort((a, b) => b.product_count - a.product_count);
  return showAllCats.value ? sorted : sorted.slice(0, 10);
});
const title = computed(() => {
  if (q.value.search) return t('market.searchFor', { q: q.value.search });
  if (q.value.category) return catName(activeCategory.value) || q.value.category;
  if (q.value.store) return t('market.fromStore', { name: storeName.value || q.value.store });
  if (q.value.type) return t(`market.types.${q.value.type}`);
  if (q.value.on_sale) return t('nav.deals');
  return t('market.browseAll');
});

const setQuery = (patch) => {
  const next = { ...route.query, page: undefined, ...patch };
  Object.keys(next).forEach((k) => (next[k] === '' || next[k] == null) && delete next[k]);
  router.push({ query: next });
};
const toggle = (key) => setQuery({ [key]: q.value[key] ? undefined : '1' });
const applyPrice = () => setQuery({ min_price: price.min, max_price: price.max });
const clearAll = () => router.push({ query: q.value.sort ? { sort: q.value.sort } : {} });

const chips = computed(() => {
  const out = [];
  const push = (label, ...keys) => out.push({ label, clear: () => setQuery(Object.fromEntries(keys.map((k) => [k, undefined]))) });
  if (q.value.search) push(`«${q.value.search}»`, 'search');
  if (q.value.category) push(catName(activeCategory.value) || q.value.category, 'category');
  if (q.value.type) push(t(`market.types.${q.value.type}`), 'type');
  if (q.value.store) push(storeName.value || q.value.store, 'store');
  if (q.value.min_price || q.value.max_price) push(`${q.value.min_price || 0} – ${q.value.max_price || '∞'}`, 'min_price', 'max_price');
  if (q.value.on_sale) push(t('shop.onSaleOnly'), 'on_sale');
  if (q.value.in_stock) push(t('market.inStock'), 'in_stock');
  if (q.value.verified) push(t('market.verifiedOnly'), 'verified');
  return out;
});

const refresh = async () => {
  price.min = q.value.min_price || '';
  price.max = q.value.max_price || '';
  page.value = Math.max(1, Number(q.value.page) || 1);
  const params = { sort: sort.value };
  FILTERS.forEach((k) => q.value[k] && (params[k] = q.value[k]));
  await load(params);
  if (q.value.store) storeName.value = items.value[0]?.store_name || '';
  setSeo({ title: title.value });
};
const changePage = (n) => {
  router.push({ query: { ...route.query, page: n > 1 ? n : undefined } });
  window.scrollTo({ top: 0, behavior: 'smooth' });
};

watch(() => route.query, () => route.name === 'products' && refresh());
onMounted(async () => {
  refresh();
  try {
    categories.value = (await storefront.categories()).data || [];
  } catch {
    categories.value = [];
  }
});
</script>

<template>
  <div class="min-h-full bg-lightbg">
    <PageHero :title="title" :subtitle="loading ? '' : $t('market.products', { n: total })" :items="[{ label: $t('nav.shop'), to: { name: 'products' } }, ...(q.category ? [{ label: catName(activeCategory) || q.category }] : [])]" />

    <div class="container grid items-start gap-5 pb-10 pt-4 lg:grid-cols-[250px_1fr]">
      <!-- Filters: sidebar on desktop, bottom sheet on mobile -->
      <div v-if="panel" class="fixed inset-0 z-50 bg-black/50 lg:hidden" @click="panel = false"></div>
      <aside
        :class="panel ? 'fixed inset-x-0 bottom-0 z-50 max-h-[85vh] overflow-y-auto rounded-t-3xl bg-white p-5 lg:static lg:max-h-none lg:overflow-visible lg:rounded-xl lg:p-5' : 'hidden rounded-xl bg-white p-5 lg:block'"
        :aria-label="$t('shop.filter')"
      >
        <div class="mb-4 flex items-center justify-between lg:hidden">
          <h2 class="text-lg font-bold">{{ $t('shop.filter') }}</h2>
          <button class="grid h-10 w-10 place-items-center rounded-full hover:bg-lightbg" :aria-label="$t('common.close')" @click="panel = false"><X class="h-5 w-5" /></button>
        </div>
        <div class="space-y-7">
          <section>
            <h3 class="mb-3 font-bold text-ink">{{ $t('shop.categories') }}</h3>
            <ul class="space-y-0.5">
              <li v-for="c in visibleCats" :key="c.name">
                <button class="flex w-full items-center justify-between gap-2 rounded-lg px-3 py-2 text-start text-sm" :class="q.category === c.name ? 'bg-primary-50 font-bold text-primary-700' : 'text-ink hover:bg-lightbg'" @click="setQuery({ category: q.category === c.name ? undefined : c.name })">
                  <span class="truncate">{{ catName(c) }}</span><span class="text-xs text-muted">{{ c.product_count }}</span>
                </button>
              </li>
            </ul>
            <button v-if="categories.length > 10" class="mt-1 px-3 text-sm font-semibold text-primary-600 hover:underline" @click="showAllCats = !showAllCats">{{ showAllCats ? $t('market.showLess') : $t('market.showAll') }}</button>
          </section>
          <section>
            <h3 class="mb-3 font-bold text-ink">{{ $t('market.priceRange') }} ({{ $t('market.currencyEGP') }})</h3>
            <form class="flex items-center gap-2" @submit.prevent="applyPrice">
              <input v-model="price.min" type="number" min="0" inputmode="numeric" class="input" :placeholder="$t('market.from')" :aria-label="$t('market.from')" />
              <input v-model="price.max" type="number" min="0" inputmode="numeric" class="input" :placeholder="$t('market.to')" :aria-label="$t('market.to')" />
              <button class="btn btn-outline btn-sm shrink-0 !px-3 !py-2">{{ $t('market.applyPrice') }}</button>
            </form>
          </section>
          <section class="space-y-3">
            <label v-for="f in [['on_sale', 'shop.onSaleOnly'], ['in_stock', 'market.inStock'], ['verified', 'market.verifiedOnly']]" :key="f[0]" class="flex items-center gap-2.5 text-sm text-ink">
              <input type="checkbox" :checked="!!q[f[0]]" class="h-4 w-4 accent-primary-600" @change="toggle(f[0])" /> {{ $t(f[1]) }}
            </label>
          </section>
          <button class="btn btn-primary w-full lg:hidden" @click="panel = false">{{ $t('market.showResults', { n: total }) }}</button>
        </div>
      </aside>

      <div class="min-w-0">
        <div class="mb-3 flex flex-wrap items-center gap-2">
          <button class="btn btn-outline lg:hidden" @click="panel = true"><SlidersHorizontal class="h-4 w-4" /> {{ $t('shop.filter') }}</button>
          <button v-for="c in chips" :key="c.label" class="chip border-slate-200 bg-white text-ink hover:border-ink" @click="c.clear()">{{ c.label }} <X class="h-3.5 w-3.5" /></button>
          <button v-if="chips.length > 1" class="px-2 text-sm font-semibold text-primary-600 hover:underline" @click="clearAll">{{ $t('shop.clearFilters') }}</button>
          <label class="ms-auto flex items-center gap-2 text-sm text-muted">
            <span class="hidden sm:inline">{{ $t('market.sort') }}</span>
            <select class="input w-auto" :value="sort" :aria-label="$t('market.sort')" @change="setQuery({ sort: $event.target.value === 'newest' ? undefined : $event.target.value })">
              <option v-for="s in ['newest', 'rating', 'price_asc', 'price_desc']" :key="s" :value="s">{{ $t(`market.sorts.${s}`) }}</option>
            </select>
          </label>
        </div>

        <div v-if="loading" class="grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:gap-3 xl:grid-cols-4 2xl:grid-cols-5"><ProductSkeleton v-for="n in 12" :key="n" /></div>
        <template v-else-if="items.length">
          <div class="grid grid-cols-2 gap-2.5 sm:grid-cols-3 lg:gap-3 xl:grid-cols-4 2xl:grid-cols-5">
            <ProductCard v-for="p in items" :key="p.id" :product="p" :adding="adding === p.id" @add="add" />
          </div>
          <div v-if="totalPages > 1" class="mt-10"><Pagination :page="page" :page-size="PAGE_SIZE" :total="total" @update:page="changePage" /></div>
        </template>
        <EmptyState v-else :title="$t('shop.noProducts')" :message="$t('shop.noProductsMsg')">
          <button class="btn btn-primary btn-sm" @click="clearAll">{{ $t('shop.clearFilters') }}</button>
        </EmptyState>
      </div>
    </div>
  </div>
</template>
