<script setup>
import { ref } from 'vue';
import { ChevronLeft, ChevronRight } from 'lucide-vue-next';

// Swipe on touch, arrows and dots elsewhere. It never moves by itself.
const slides = [
  { key: 'shop', image: '/images/hero.webp', to: { name: 'products' } },
  { key: 'deals', image: '/images/shopper.webp', to: { name: 'products', query: { on_sale: 1 } } },
  { key: 'sell', image: '/images/warehouse.webp', to: { name: 'open-store' } }
];
const track = ref(null);
const current = ref(0);

const go = (i) => {
  const next = (i + slides.length) % slides.length;
  track.value?.children[next]?.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'start' });
};
// scrollLeft counts down from 0 in right-to-left pages, hence the abs().
const onScroll = (e) => (current.value = Math.round(Math.abs(e.target.scrollLeft) / e.target.clientWidth));
</script>

<template>
  <section class="relative" aria-roledescription="carousel" :aria-label="$t('market.hero.title')">
    <div ref="track" class="hero-scroll flex snap-x snap-mandatory overflow-x-auto" @scroll.passive="onScroll">
      <RouterLink v-for="(s, i) in slides" :key="s.key" :to="s.to" class="relative block h-[230px] w-full shrink-0 snap-start overflow-hidden bg-coal text-white sm:h-[300px] lg:h-[430px]">
        <img :src="s.image" alt="" class="absolute inset-0 h-full w-full object-cover object-[50%_30%]" :fetchpriority="i ? 'low' : 'high'" :loading="i ? 'lazy' : 'eager'" />
        <span class="absolute inset-0 bg-gradient-to-r from-black/85 via-black/45 to-black/5 rtl:bg-gradient-to-l"></span>
        <span class="container relative flex h-full flex-col items-start justify-center pb-6 lg:px-24 lg:pb-24">
          <component :is="i ? 'h2' : 'h1'" class="max-w-[21ch] text-balance font-heading text-2xl font-extrabold leading-snug sm:text-4xl sm:leading-snug lg:text-[44px] lg:leading-snug">{{ $t(`market.slides.${s.key}`) }}</component>
          <span class="mt-2 max-w-sm text-sm text-white/85 lg:text-lg">{{ $t(`market.slides.${s.key}Text`) }}</span>
          <span class="btn btn-primary mt-4 lg:mt-6 lg:px-7 lg:py-3 lg:text-base">{{ $t(`market.slides.${s.key}Cta`) }}</span>
        </span>
      </RouterLink>
    </div>
    <button type="button" class="hero-arrow start-3" :aria-label="$t('market.slides.previous')" @click="go(current - 1)"><ChevronLeft class="h-6 w-6 rtl:rotate-180" /></button>
    <button type="button" class="hero-arrow end-3" :aria-label="$t('market.slides.next')" @click="go(current + 1)"><ChevronRight class="h-6 w-6 rtl:rotate-180" /></button>
    <div class="absolute inset-x-0 bottom-1 flex justify-center lg:bottom-[104px]">
      <button v-for="(s, i) in slides" :key="s.key" type="button" class="grid h-6 place-items-center px-1" :aria-label="$t('market.slides.goTo', { n: i + 1 })" :aria-current="i === current" @click="go(i)">
        <span class="block h-1.5 rounded-full transition-all" :class="i === current ? 'w-6 bg-white' : 'w-1.5 bg-white/50'"></span>
      </button>
    </div>
  </section>
</template>

<style scoped>
.hero-arrow {
  @apply absolute top-[36%] hidden h-12 w-12 place-items-center rounded-full bg-black/40 text-white hover:bg-black/70 lg:grid;
}
</style>
