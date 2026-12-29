<script setup>
import { computed } from 'vue';
import { storeBanner } from '@/utils/media';

const props = defineProps({
  name: { type: String, default: '' },
  tagline: { type: String, default: '' },
  slug: { type: String, default: '' },
  accent: { type: String, default: '#E60000' },
  logo: { type: String, default: '' },
  banner: { type: String, default: '' },
  categories: { type: Array, default: () => [] }
});
const initial = computed(() => Array.from(props.name.trim())[0] || 'E');
</script>

<template>
  <div class="overflow-hidden rounded-2xl border border-slate-200 bg-white" :style="{ '--store': accent }">
    <div class="h-28" :style="banner ? {} : { background: 'var(--store)' }"><img v-if="banner" :src="storeBanner({ banner })" alt="" class="h-full w-full object-cover" /></div>
    <div class="px-4 pb-5">
      <div class="relative -mt-8 grid h-16 w-16 place-items-center overflow-hidden rounded-2xl border-4 border-white text-2xl font-extrabold text-white dark:border-[#202224]" :style="{ background: 'var(--store)' }">
        <img v-if="logo" :src="logo" alt="" class="h-full w-full object-cover" /><span v-else>{{ initial }}</span>
      </div>
      <p class="mt-2 truncate font-heading text-lg font-extrabold text-ink">{{ name || $t('launch.yourStore') }}</p>
      <p class="truncate text-sm text-muted">{{ tagline || $t('launch.yourTagline') }}</p>
      <p v-if="slug" class="mt-1 truncate text-xs text-muted" dir="ltr">/store/{{ slug }}</p>
      <div class="mt-3 flex flex-wrap gap-1.5">
        <span class="rounded-full px-3 py-1 text-xs font-semibold text-white" :style="{ background: 'var(--store)' }">{{ $t('common.all') }}</span>
        <span v-for="c in categories" :key="c" class="rounded-full border border-slate-200 px-3 py-1 text-xs font-semibold text-ink">{{ c }}</span>
      </div>
    </div>
  </div>
</template>
