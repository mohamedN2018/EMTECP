<script setup>
import { computed } from 'vue';
import { BadgeCheck, Heart, Loader2, ShoppingCart, Star } from 'lucide-vue-next';
import { productImage, onImgError, money, discountPercent } from '@/utils/media';
import { useWishlist } from '@/composables/useWishlist';

const props = defineProps({
  product: { type: Object, required: true },
  adding: { type: Boolean, default: false }
});
const emit = defineEmits(['add']);

const { add: saveWishlist, saving: wishSaving } = useWishlist();

const p = computed(() => props.product);
const to = computed(() => ({ name: 'product', params: { id: p.value.id } }));
const off = computed(() => discountPercent(p.value.price, p.value.compare_at_price));
const storeName = computed(() => p.value.store_name || p.value.store_slug);
// Sold out only when the backend explicitly says so (undefined = assume sellable).
const soldOut = computed(() => p.value.in_stock === false);
</script>

<template>
  <article class="group relative flex h-full flex-col overflow-hidden rounded-xl border border-slate-200 bg-white transition-shadow hover:shadow-pop">
    <div class="relative overflow-hidden bg-lightbg">
      <RouterLink :to="to" tabindex="-1" aria-hidden="true">
        <img
          :src="productImage(p)"
          :alt="p.name"
          loading="lazy"
          decoding="async"
          width="450"
          height="450"
          class="aspect-square w-full object-cover"
          :class="{ 'opacity-50 grayscale': soldOut }"
          @error="onImgError"
        />
      </RouterLink>
      <span v-if="soldOut" class="absolute start-2 top-2 rounded bg-coal px-2 py-0.5 text-xs font-bold text-white">{{ $t('product.outOfStock') }}</span>
      <button
        type="button"
        class="absolute end-2 top-2 grid h-9 w-9 place-items-center rounded-full bg-white text-ink shadow-card hover:text-primary-600 disabled:opacity-50"
        :aria-label="$t('market.saveItem')"
        :disabled="wishSaving === p.id"
        @click="saveWishlist(p)"
      >
        <Heart class="h-4 w-4" />
      </button>
      <button
        type="button"
        class="absolute bottom-2 end-2 grid h-10 w-10 place-items-center rounded-lg bg-white text-primary-600 shadow-pop transition-colors hover:bg-primary-600 hover:text-white disabled:cursor-not-allowed disabled:text-slate-400 disabled:hover:bg-white"
        :disabled="adding || soldOut"
        :aria-label="`${$t('market.addToCart')}: ${p.name}`"
        :title="soldOut ? $t('product.outOfStock') : $t('market.addToCart')"
        @click="emit('add', p)"
      >
        <Loader2 v-if="adding" class="h-5 w-5 animate-spin" />
        <ShoppingCart v-else class="h-5 w-5" />
      </button>
    </div>

    <div class="flex flex-1 flex-col p-3">
      <RouterLink :to="to" class="clamp-2 min-h-[2.75rem] text-sm font-medium leading-[1.375rem] text-ink hover:text-primary-600">{{ p.name }}</RouterLink>
      <p v-if="p.review_count" class="mt-1 flex items-center gap-1 text-xs text-muted">
        <Star class="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
        <b class="text-ink">{{ Number(p.rating).toFixed(1) }}</b> ({{ p.review_count }})
      </p>
      <p class="mt-1.5 whitespace-nowrap font-heading text-lg font-extrabold leading-6 text-ink">{{ money(p.price, p.currency) }}</p>
      <p v-if="off" class="flex flex-wrap items-center gap-x-2 text-xs">
        <del class="whitespace-nowrap text-muted">{{ money(p.compare_at_price, p.currency) }}</del>
        <b class="whitespace-nowrap text-primary-600">{{ $t('market.off', { n: off }) }}</b>
      </p>
      <RouterLink v-if="storeName" :to="{ name: 'store', params: { slug: p.store_slug } }" class="mt-auto flex min-w-0 items-center gap-1 pt-2 text-xs text-muted hover:text-primary-600">
        <span class="truncate">{{ storeName }}</span>
        <BadgeCheck v-if="p.store_verified" class="h-3.5 w-3.5 shrink-0 text-accent-deep dark:text-accent" :aria-label="$t('market.verified')" />
      </RouterLink>
    </div>
  </article>
</template>
