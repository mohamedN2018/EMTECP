<script setup>
import { ref, computed } from 'vue';
import { ChevronLeft, ChevronRight } from 'lucide-vue-next';
import ProductCard from '@/components/ProductCard.vue';
import { dir } from '@/i18n';

const props = defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  products: { type: Array, default: () => [] },
  addingId: { type: [String, Number, null], default: null },
  link: { type: Object, default: null }
});
const emit = defineEmits(['add']);

const scroller = ref(null);
const list = computed(() => props.products.filter(Boolean));
// "Next" runs with the reading direction: left in Arabic, right in English.
const move = (step) => {
  const el = scroller.value;
  el?.scrollBy({ left: step * el.clientWidth * 0.8 * (dir.value === 'rtl' ? -1 : 1), behavior: 'smooth' });
};
</script>

<template>
  <section v-if="list.length" class="min-w-0">
    <div class="mb-4 flex items-end justify-between gap-4">
      <div>
        <h2 class="panel-title">{{ title }}</h2>
        <p v-if="subtitle" class="mt-1 text-sm text-muted">{{ subtitle }}</p>
      </div>
      <div class="flex shrink-0 items-center gap-2">
        <RouterLink v-if="link" :to="link" class="px-2 text-sm font-semibold text-primary-600 hover:underline">{{ $t('market.viewAll') }}</RouterLink>
        <template v-if="list.length > 5">
          <button type="button" class="hidden h-9 w-9 place-items-center rounded-full border border-slate-200 text-ink hover:border-ink lg:grid" :aria-label="$t('common.back')" @click="move(-1)"><ChevronLeft class="h-4 w-4 rtl:rotate-180" /></button>
          <button type="button" class="hidden h-9 w-9 place-items-center rounded-full border border-slate-200 text-ink hover:border-ink lg:grid" :aria-label="$t('market.more')" @click="move(1)"><ChevronRight class="h-4 w-4 rtl:rotate-180" /></button>
        </template>
      </div>
    </div>
    <div ref="scroller" class="hero-scroll flex snap-x gap-3 overflow-x-auto pb-1">
      <div v-for="p in list" :key="p.id" class="w-[46%] shrink-0 snap-start sm:w-[30%] lg:w-[calc((100%-3rem)/5)] xl:w-[calc((100%-3.75rem)/6)]">
        <ProductCard :product="p" :adding="addingId === p.id" @add="emit('add', $event)" />
      </div>
    </div>
  </section>
</template>
