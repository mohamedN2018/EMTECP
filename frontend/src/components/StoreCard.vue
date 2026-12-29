<script setup>
import { BadgeCheck, MapPin, Star } from 'lucide-vue-next';
import { storeBanner, storeLogo, onImgError } from '@/utils/media';

defineProps({ store: { type: Object, required: true } });
</script>

<template>
  <RouterLink
    :to="{ name: 'store', params: { slug: store.slug } }"
    class="group flex h-full flex-col overflow-hidden rounded-2xl border border-slate-200 bg-white transition hover:border-slate-300 hover:shadow-pop"
  >
    <div class="relative h-32 overflow-hidden bg-lightbg">
      <img :src="storeBanner(store)" alt="" loading="lazy" class="h-full w-full object-cover transition-transform duration-500 group-hover:scale-[1.04] motion-reduce:transform-none" @error="onImgError" />
    </div>
    <div class="flex flex-1 gap-3 p-4">
      <img :src="storeLogo(store)" :alt="store.name" loading="lazy" width="64" height="64" class="relative -mt-9 h-16 w-16 shrink-0 rounded-2xl border-[3px] border-white object-cover dark:border-[#202224]" @error="onImgError" />
      <div class="min-w-0 flex-1">
        <h3 class="flex items-center gap-1 font-heading text-base font-bold text-ink">
          <span class="truncate group-hover:text-primary-600">{{ store.name }}</span>
          <BadgeCheck v-if="store.is_verified" class="h-4 w-4 shrink-0 text-accent-deep dark:text-accent" :aria-label="$t('market.verified')" />
        </h3>
        <p v-if="store.tagline || store.description" class="clamp-1 text-sm text-muted">{{ store.tagline || store.description }}</p>
        <p class="mt-2 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted">
          <span v-if="store.review_count" class="flex items-center gap-1"><Star class="h-3.5 w-3.5 fill-amber-400 text-amber-400" /><b class="text-ink">{{ Number(store.rating).toFixed(1) }}</b></span>
          <span>{{ $t('market.products', { n: store.product_count }) }}</span>
          <span v-if="store.city" class="flex items-center gap-1"><MapPin class="h-3.5 w-3.5" />{{ store.city }}</span>
        </p>
      </div>
    </div>
  </RouterLink>
</template>
