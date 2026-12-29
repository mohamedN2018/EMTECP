<script setup>
import { ref, reactive, computed, onMounted } from 'vue';
import { BadgeCheck, MessageSquareText, ScrollText, Truck } from 'lucide-vue-next';
import HeroSlider from '@/components/HeroSlider.vue';
import ProductCarousel from '@/components/ProductCarousel.vue';
import ProductSkeleton from '@/components/ProductSkeleton.vue';
import StoreCard from '@/components/StoreCard.vue';
import EmptyState from '@/components/ui/EmptyState.vue';
import { storefront } from '@/services/storefront';
import { useAddToCart } from '@/composables/useAddToCart';
import { catImage, productImage, onImgError } from '@/utils/media';
import { getRecentlyViewed } from '@/utils/recent';
import { catName } from '@/utils/i18nData';

const { add, adding } = useAddToCart();

const loading = ref(true);
const home = reactive({ categories: [], groups: [], deals: [], newest: [], top_rated: [], stores: [] });
const recent = ref(getRecentlyViewed());

const topCategories = computed(() => [...home.categories].sort((a, b) => b.product_count - a.product_count).slice(0, 14));
// Departments most people come for lead; the rest follow.
const ORDER = ['electronics', 'fashion', 'home', 'grocery', 'beauty', 'kids', 'sports', 'general'];
const groups = computed(() => [...home.groups].sort((a, b) => ORDER.indexOf(a.type) - ORDER.indexOf(b.type)));
const empty = computed(() => !loading.value && !home.newest.length);

const trust = [
  { icon: BadgeCheck, key: 'verified' },
  { icon: ScrollText, key: 'policy' },
  { icon: MessageSquareText, key: 'reviews' },
  { icon: Truck, key: 'track' }
];

onMounted(async () => {
  try {
    Object.assign(home, (await storefront.home()).data);
  } catch {
    /* the page falls back to its empty state */
  } finally {
    loading.value = false;
  }
});
</script>

<template>
  <div class="bg-lightbg pb-8 lg:pb-12">
    <HeroSlider />

    <div class="container space-y-3 lg:space-y-5">
      <!-- Departments: four products each -->
      <section v-if="loading || groups.length" class="relative -mt-3 grid grid-cols-2 gap-3 lg:-mt-24 lg:grid-cols-4 lg:gap-5">
        <template v-if="loading"><div v-for="n in 4" :key="n" class="panel"><div class="skeleton h-5 w-1/2 rounded"></div><div class="skeleton mt-4 aspect-square rounded-lg"></div></div></template>
        <div v-for="g in groups" v-else :key="g.type" class="panel flex flex-col !p-3 lg:!p-5">
          <h2 class="panel-title mb-3 !text-base lg:!text-[21px]">{{ $t(`market.types.${g.type}`) }}</h2>
          <div class="grid flex-1 grid-cols-2 gap-2 lg:gap-4">
            <RouterLink v-for="p in g.products" :key="p.id" :to="{ name: 'product', params: { id: p.id } }" class="group min-w-0 text-ink">
              <img :src="productImage(p)" :alt="p.name" loading="lazy" width="200" height="200" class="aspect-square w-full rounded-lg bg-lightbg object-cover" @error="onImgError" />
              <span class="mt-1.5 hidden truncate text-xs group-hover:text-primary-600 lg:block">{{ p.name }}</span>
            </RouterLink>
          </div>
          <RouterLink :to="{ name: 'products', query: { type: g.type } }" class="mt-3 text-sm font-semibold text-primary-600 hover:underline">{{ $t('market.shopAll') }}</RouterLink>
        </div>
      </section>

      <!-- Categories -->
      <section v-if="topCategories.length" class="panel">
        <h2 class="panel-title mb-4">{{ $t('market.categories') }}</h2>
        <div class="hero-scroll grid auto-cols-[76px] grid-flow-col grid-rows-2 gap-x-3 gap-y-4 overflow-x-auto lg:auto-cols-auto lg:grid-flow-row lg:grid-cols-7 lg:grid-rows-none xl:grid-cols-[repeat(14,minmax(0,1fr))]">
          <RouterLink v-for="c in topCategories" :key="c.name" :to="{ name: 'products', query: { category: c.name } }" class="group text-center text-ink">
            <img :src="catImage(c)" alt="" loading="lazy" width="96" height="96" class="mx-auto aspect-square w-full max-w-24 rounded-full bg-lightbg object-cover ring-primary-600 ring-offset-2 group-hover:ring-2 dark:ring-offset-[#202224]" @error="onImgError" />
            <span class="clamp-2 mt-2 text-xs font-semibold leading-[1.15rem] group-hover:text-primary-600">{{ catName(c) }}</span>
          </RouterLink>
        </div>
      </section>

      <!-- Deals -->
      <div v-if="home.deals.length" class="panel"><ProductCarousel :title="$t('market.deals')" :products="home.deals" :adding-id="adding" :link="{ name: 'products', query: { on_sale: 1 } }" @add="add" /></div>

      <!-- Newest -->
      <div v-if="loading" class="panel grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6"><ProductSkeleton v-for="n in 6" :key="n" /></div>
      <div v-else-if="home.newest.length" class="panel"><ProductCarousel :title="$t('market.newest')" :products="home.newest" :adding-id="adding" :link="{ name: 'products' }" @add="add" /></div>
      <div v-if="empty" class="panel mt-5"><EmptyState :title="$t('shop.noProducts')" :message="$t('home.noProductsYetMsg')" /></div>

      <!-- Stores -->
      <section v-if="home.stores.length" class="panel">
        <div class="mb-4 flex items-end justify-between gap-4">
          <h2 class="panel-title">{{ $t('market.stores') }}</h2>
          <RouterLink :to="{ name: 'stores' }" class="shrink-0 text-sm font-semibold text-primary-600 hover:underline">{{ $t('market.allStores') }}</RouterLink>
        </div>
        <div class="hero-scroll flex snap-x gap-3 overflow-x-auto sm:grid sm:grid-cols-2 lg:grid-cols-3 lg:gap-4">
          <div v-for="s in home.stores.slice(0, 6)" :key="s.id" class="w-[80%] shrink-0 snap-start sm:w-auto"><StoreCard :store="s" /></div>
        </div>
      </section>

      <div v-if="home.top_rated.length >= 4" class="panel"><ProductCarousel :title="$t('market.topRated')" :products="home.top_rated" :adding-id="adding" :link="{ name: 'products', query: { sort: 'rating' } }" @add="add" /></div>

      <!-- Sell with us -->
      <section class="flex flex-col items-start justify-between gap-4 rounded-xl bg-coal p-5 text-white sm:flex-row sm:items-center lg:px-8 lg:py-7">
        <div><h2 class="font-heading text-xl font-extrabold lg:text-2xl">{{ $t('market.sell.title') }}</h2><p class="mt-1 text-sm leading-6 text-white/75">{{ $t('market.sell.text') }}</p></div>
        <RouterLink :to="{ name: 'open-store' }" class="btn btn-primary btn-lg shrink-0">{{ $t('market.sell.cta') }}</RouterLink>
      </section>

      <div v-if="recent.length" class="panel"><ProductCarousel :title="$t('market.recent')" :products="recent" :adding-id="adding" @add="add" /></div>

      <ul class="panel grid grid-cols-2 gap-4 lg:grid-cols-4">
        <li v-for="item in trust" :key="item.key" class="flex items-start gap-3">
          <component :is="item.icon" class="mt-0.5 h-6 w-6 shrink-0 text-primary-600" />
          <div><h3 class="text-sm font-bold text-ink">{{ $t(`market.trust.${item.key}`) }}</h3><p class="mt-0.5 text-xs leading-5 text-muted">{{ $t(`market.trust.${item.key}Text`) }}</p></div>
        </li>
      </ul>
    </div>
  </div>
</template>
