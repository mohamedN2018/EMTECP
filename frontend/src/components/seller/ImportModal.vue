<script setup>
import { ref, computed, watch } from 'vue';
import { Download, FileSpreadsheet } from 'lucide-vue-next';
import Modal from '@/components/ui/Modal.vue';
import Spinner from '@/components/ui/Spinner.vue';
import { seller } from '@/services/seller';
import { errorMessage } from '@/services/http';
import { t, te } from '@/i18n';

// Upload → review every row → import. Nothing is written before the last step.
const open = defineModel({ type: Boolean, default: false });
const emit = defineEmits(['done']);

const input = ref(null);
const file = ref(null);
const report = ref(null);
const busy = ref(false);
const error = ref('');
const over = ref(false);

const counts = computed(() => report.value?.summary || {});
const good = computed(() => (counts.value.create || 0) + (counts.value.update || 0));
const finished = computed(() => report.value && !report.value.dry_run);
// Problems first: that is what the seller has to act on.
const rows = computed(() => [...(report.value?.rows || [])].sort((a, b) => (b.action === 'error') - (a.action === 'error')).slice(0, 100));
const tone = { create: 'bg-emerald-50 text-emerald-700', update: 'bg-sky-50 text-sky-700', error: 'bg-rose-50 text-rose-700' };
const reason = (code) => (te(`imports.errors.${code}`) ? t(`imports.errors.${code}`) : code);

const reset = () => {
  file.value = report.value = null;
  error.value = '';
};
watch(open, (is) => is && reset());

const send = async (dryRun) => {
  busy.value = true;
  error.value = '';
  try {
    report.value = (await seller.importCatalog(file.value, dryRun)).data;
    if (!dryRun) emit('done');
  } catch (e) {
    error.value = errorMessage(e);
    report.value = null;
  } finally {
    busy.value = false;
  }
};
const pick = (chosen) => {
  over.value = false;
  if (!chosen) return;
  file.value = chosen;
  send(true);
};
const onInput = (e) => {
  pick(e.target.files?.[0]);
  e.target.value = '';
};
</script>

<template>
  <Modal v-model="open" :title="$t('imports.title')" size="lg">
    <template v-if="!report">
      <p class="text-sm text-muted">{{ $t('imports.text') }}</p>
      <button
        type="button"
        class="mt-4 flex w-full flex-col items-center gap-2 rounded-xl border-2 border-dashed p-8 text-center transition"
        :class="over ? 'border-primary-600 bg-primary-50' : 'border-slate-300 hover:border-slate-400'"
        :disabled="busy"
        @click="input.click()"
        @dragover.prevent="over = true"
        @dragleave.prevent="over = false"
        @drop.prevent="pick($event.dataTransfer?.files?.[0])"
      >
        <Spinner v-if="busy" :size="26" :label="$t('imports.checking')" />
        <template v-else>
          <FileSpreadsheet class="h-8 w-8 text-primary-600" />
          <span class="font-semibold">{{ $t('imports.pick') }}</span>
          <span class="text-xs text-muted">{{ $t('imports.limits') }}</span>
        </template>
      </button>
      <input ref="input" type="file" accept=".xlsx,.csv" class="hidden" :aria-label="$t('imports.pick')" @change="onInput" />
      <p v-if="error" class="mt-3 text-sm text-rose-600" role="alert">{{ error }}</p>
      <a href="/templates/products-template.csv" download class="mt-4 inline-flex items-center gap-2 text-sm font-semibold text-primary-600 hover:underline"><Download class="h-4 w-4" /> {{ $t('imports.template') }}</a>
    </template>

    <template v-else>
      <p v-if="finished" class="rounded-lg bg-emerald-50 px-4 py-3 text-sm font-medium text-emerald-700" role="status">{{ $t('imports.done', { c: counts.create, u: counts.update }) }}</p>
      <p v-if="counts.error" class="mt-2 rounded-lg bg-rose-50 px-4 py-3 text-sm text-rose-700">{{ $t('imports.someErrors', { n: counts.error }) }}</p>
      <div class="mt-4 max-h-[45vh] overflow-auto rounded-lg border border-slate-200">
        <table class="w-full min-w-[480px] text-start text-sm">
          <tbody>
            <tr v-for="r in rows" :key="r.row" class="border-b border-slate-100 last:border-0">
              <td class="whitespace-nowrap px-3 py-2 text-xs text-muted">{{ $t('imports.row') }} {{ r.row }}</td>
              <td class="px-3 py-2"><span class="font-medium">{{ r.name || '—' }}</span> <span class="text-xs text-muted" dir="ltr">{{ r.sku }}</span></td>
              <td class="whitespace-nowrap px-3 py-2">{{ r.price }}</td>
              <td class="px-3 py-2">
                <span class="chip border-0" :class="tone[r.action]">{{ $t('imports.' + r.action) }}</span>
                <span v-if="r.errors.length" class="mt-1 block text-xs text-rose-600">{{ r.errors.map(reason).join('، ') }}</span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </template>

    <template #footer>
      <div class="flex justify-end gap-2">
        <button v-if="report" class="btn btn-ghost" :disabled="busy" @click="reset">{{ $t('imports.another') }}</button>
        <button v-if="report && !finished" class="btn btn-primary" :disabled="busy || !good" @click="send(false)">
          <Spinner v-if="busy" :size="18" /><span v-else>{{ $t('imports.run', { n: good }) }}</span>
        </button>
        <button v-else class="btn btn-ghost" @click="open = false">{{ $t('common.close') }}</button>
      </div>
    </template>
  </Modal>
</template>
