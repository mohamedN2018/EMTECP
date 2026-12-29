<script setup>
import { ref, computed, watch } from 'vue';
import { useRoute } from 'vue-router';
import { BadgeCheck, Mail, MapPin, Package, Phone, Share2, Star } from 'lucide-vue-next';
import ProductCard from '@/components/ProductCard.vue';
import ProductSkeleton from '@/components/ProductSkeleton.vue';
import EmptyState from '@/components/ui/EmptyState.vue';
import Pagination from '@/components/ui/Pagination.vue';
import Spinner from '@/components/ui/Spinner.vue';
import { storefront } from '@/services/storefront';
import { usePaginated } from '@/composables/usePaginated';
import { useAddToCart } from '@/composables/useAddToCart';
import { useUiStore } from '@/stores/ui';
import { storeBanner, storeLogo, onImgError } from '@/utils/media';
import { catName } from '@/utils/i18nData';
import { setSeo } from '@/utils/seo';
import { t, locale } from '@/i18n';

const route = useRoute();
const ui = useUiStore();
const { add, adding } = useAddToCart();

const store = ref(null);
const loadingStore = ref(true);
const notFound = ref(false);
const category = ref('');
const sort = ref('newest');
const tab = ref('products');

const { items, page, total, totalPages, loading, load } = usePaginated((params) => storefront.storeProducts(route.params.slug, params));

const refresh = () => load({ sort: sort.value, ...(category.value ? { category: category.value } : {}) });
const pick = (name) => {
  category.value = name;
  page.value = 1;
  refresh();
};
const resort = () => {
  page.value = 1;
  refresh();
};
const changePage = (n) => {
  page.value = n;
  refresh();
  window.scrollTo({ top: 0, behavior: 'smooth' });
};
const since = computed(() =>
  store.value?.created_at
    ? new Date(store.value.created_at).toLocaleDateString(locale.value === 'ar' ? 'ar-EG' : 'en-GB', { year: 'numeric', month: 'long' })
    : ''
);
const policies = computed(() => [
  { key: 'shipping', text: store.value?.shipping_policy },
  { key: 'returns', text: store.value?.return_policy }
]);

const share = async () => {
  const data = { title: store.value.name, url: window.location.href };
  try {
    if (navigator.share) await navigator.share(data);
    else {
      await navigator.clipboard.writeText(data.url);
      ui.success(t('market.store.copied'));
    }
  } catch {
    /* the visitor closed the share sheet */
  }
};

const loadStore = async (slug) => {
  loadingStore.value = true;
  notFound.value = false;
  category.value = '';
  sort.value = 'newest';
  tab.value = 'products';
  page.value = 1;
  try {
    store.value = (await storefront.store(slug)).data;
    refresh();
    setSeo({ title: store.value.name, description: store.value.tagline || store.value.description, image: store.value.banner || store.value.logo });
  } catch {
    notFound.value = true;
  } finally {
    loadingStore.value = false;
  }
};
watch(() => route.params.slug, (slug) => slug && loadStore(slug), { immediate: true });
</script>

<template>
  <div>
    <div v-if="loadingStore" class="flex min-h-[50vh] items-center justify-center"><Spinner :size="30" :label="$t('stores.title')" /></div>
    <div v-else-if="notFound || !store" class="container py-16">
      <EmptyState :title="$t('stores.storeNotFound')" :message="$t('stores.storeNotFoundMsg')"><RouterLink :to="{ name: 'stores' }" class="btn btn-primary btn-sm">{{ $t('stores.allStores') }}</RouterLink></EmptyState>
    </div>

    <div v-else :style="{ '--store': store.accent_color || 'rgb(var(--c-primary-600))' }">
      <div class="container pt-4 lg:pt-6">
        <div class="h-44 overflow-hidden rounded-3xl bg-lightbg sm:h-60 lg:h-80"><img :src="storeBanner(store, 1600, 640)" alt="" fetchpriority="high" class="h-full w-full object-cover" @error="onImgError" /></div>
        <div class="flex flex-wrap items-end gap-x-5 gap-y-4 px-2 sm:px-6">
          <img :src="storeLogo(store, 128)" :alt="store.name" width="128" height="128" class="relative -mt-12 h-24 w-24 rounded-3xl border-4 border-white object-cover sm:-mt-14 sm:h-32 sm:w-32 dark:border-[var(--d-page)]" @error="onImgError" />
          <div class="min-w-0 flex-1 basis-60 pt-3">
            <h1 class="flex flex-wrap items-center gap-2 font-heading text-2xl font-extrabold text-ink lg:text-3xl">
              {{ store.name }}
              <span v-if="store.is_verified" class="inline-flex items-center gap-1 rounded-full bg-accent-soft px-2.5 py-1 text-xs font-bold text-accent-deep"><BadgeCheck class="h-4 w-4" /> {{ $t('market.verified') }}</span>
            </h1>
            <p v-if="store.tagline" class="mt-1 text-muted">{{ store.tagline }}</p>
            <p class="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-muted">
              <span class="flex items-center gap-1"><Star class="h-4 w-4 fill-amber-400 text-amber-400" /><template v-if="store.review_count"><b class="text-ink">{{ Number(store.rating).toFixed(1) }}</b> ({{ $t('market.reviews', { n: store.review_count }) }})</template><template v-else>{{ $t('market.noReviews') }}</template></span>
              <span class="flex items-center gap-1"><Package class="h-4 w-4" /> {{ $t('market.products', { n: store.product_count }) }}</span>
              <span v-if="store.city" class="flex items-center gap-1"><MapPin class="h-4 w-4" /> {{ store.city }}</span>
            </p>
          </div>
          <button class="btn btn-outline" @click="share"><Share2 class="h-4 w-4" /> {{ $t('market.store.share') }}</button>
        </div>
      </div>

      <div class="mt-8 border-b border-slate-200">
        <div class="container flex gap-7">
          <button v-for="k in ['products', 'about']" :key="k" class="-mb-px border-b-[3px] pb-3 font-bold" :class="tab === k ? 'border-[color:var(--store)] text-ink' : 'border-transparent text-muted hover:text-ink'" @click="tab = k">{{ k === 'products' ? $t('stores.products') : $t('market.store.about') }}</button>
        </div>
      </div>

      <section v-if="tab === 'products'" class="container pt-6">
        <div class="mb-6 flex items-center gap-3">
          <div class="hero-scroll flex min-w-0 flex-1 gap-2 overflow-x-auto">
            <button v-for="c in [{ name: '' }, ...(store.categories || [])]" :key="c.name" class="shrink-0 rounded-full border px-4 py-2 text-sm font-semibold" :class="category === c.name ? 'border-transparent text-white' : 'border-slate-200 text-ink hover:border-ink'" :style="category === c.name ? { background: 'var(--store)' } : {}" @click="pick(c.name)">{{ c.name ? catName(c) : $t('common.all') }}</button>
          </div>
          <select v-model="sort" class="input w-auto shrink-0" :aria-label="$t('market.sort')" @change="resort"><option v-for="s in ['newest', 'rating', 'price_asc', 'price_desc']" :key="s" :value="s">{{ $t(`market.sorts.${s}`) }}</option></select>
        </div>
        <div v-if="loading" class="grid grid-cols-2 gap-x-4 gap-y-8 sm:grid-cols-3 lg:grid-cols-5 lg:gap-x-5"><ProductSkeleton v-for="n in 10" :key="n" /></div>
        <template v-else-if="items.length">
          <div class="grid grid-cols-2 gap-x-4 gap-y-8 sm:grid-cols-3 lg:grid-cols-5 lg:gap-x-5"><ProductCard v-for="p in items" :key="p.id" :product="p" :adding="adding === p.id" @add="add" /></div>
          <div v-if="totalPages > 1" class="mt-10"><Pagination :page="page" :page-size="20" :total="total" @update:page="changePage" /></div>
        </template>
        <EmptyState v-else :icon="Package" :title="$t('shop.noProducts')" :message="$t('stores.noProducts')" />
      </section>

      <section v-else class="container grid gap-10 pt-8 lg:grid-cols-[1fr_320px]">
        <div class="max-w-[65ch] space-y-8">
          <p v-if="store.description" class="whitespace-pre-line text-lg leading-8 text-ink">{{ store.description }}</p>
          <div v-for="p in policies" :key="p.key">
            <h2 class="text-lg font-bold text-ink">{{ $t(`market.store.${p.key}`) }}</h2>
            <p class="mt-2 whitespace-pre-line leading-7 text-muted">{{ p.text || $t('market.store.noPolicy') }}</p>
          </div>
        </div>
        <aside class="h-fit space-y-3 rounded-2xl bg-lightbg p-6 text-sm">
          <h2 class="text-base font-bold text-ink">{{ $t('market.store.contact') }}</h2>
          <a v-if="store.phone" :href="`tel:${store.phone}`" class="flex items-center gap-2 text-ink hover:text-primary-600"><Phone class="h-4 w-4" /> <span dir="ltr">{{ store.phone }}</span></a>
          <a v-if="store.email" :href="`mailto:${store.email}`" class="flex items-center gap-2 text-ink hover:text-primary-600"><Mail class="h-4 w-4" /> <span dir="ltr" class="truncate">{{ store.email }}</span></a>
          <p class="text-muted">{{ $t('market.store.since', { date: since }) }}</p>
        </aside>
      </section>
    </div>
  </div>
</template>
