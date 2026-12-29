<script setup>
import { ChevronRight } from 'lucide-vue-next';

// Compact page header. items: [{ label, to? }] — the last item is the current page.
defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  items: { type: Array, default: () => [] }
});
</script>

<template>
  <section class="border-b border-slate-200 bg-white">
    <div class="container py-4 lg:py-5">
      <nav aria-label="breadcrumb" class="flex flex-wrap items-center gap-1.5 text-sm text-muted">
        <RouterLink :to="{ name: 'home' }" class="text-muted hover:text-primary-600">{{ $t('nav.home') }}</RouterLink>
        <template v-for="(item, i) in items" :key="i">
          <ChevronRight class="h-3.5 w-3.5 text-slate-400 rtl:rotate-180" />
          <RouterLink v-if="item.to && i < items.length - 1" :to="item.to" class="text-muted hover:text-primary-600">{{ item.label }}</RouterLink>
          <span v-else class="text-ink" aria-current="page">{{ item.label }}</span>
        </template>
      </nav>
      <h1 class="mt-1 font-heading text-xl font-extrabold text-ink lg:text-2xl">{{ title }}</h1>
      <p v-if="subtitle" class="text-sm text-muted">{{ subtitle }}</p>
    </div>
  </section>
</template>
