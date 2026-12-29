<script setup>
import { ref, computed, onMounted } from 'vue';
import { BadgeCheck, Check, Circle, ExternalLink, Rocket } from 'lucide-vue-next';
import Spinner from '@/components/ui/Spinner.vue';
import { useTenantStore } from '@/stores/tenant';
import { useUiStore } from '@/stores/ui';
import { useConsole } from '@/composables/useConsole';
import { seller } from '@/services/seller';
import { errorMessage } from '@/services/http';
import { t } from '@/i18n';

// What still stands between the seller and a live, trusted store.
const tenant = useTenantStore();
const ui = useUiStore();
const { cr } = useConsole();

const report = ref(null);
const busy = ref('');
const store = computed(() => tenant.active);
const canManage = computed(() => tenant.canManageMembers);

const LINKS = { product: 'products', shipping: 'shipping' };
const link = (key) => (LINKS[key] ? cr(LINKS[key]) : { ...cr('settings'), hash: '#brand' });
const live = computed(() => report.value?.status === 'active');
const draft = computed(() => report.value?.status === 'draft');
// Nothing left to say once the store is live, complete and verified.
const show = computed(() => report.value && (draft.value || report.value.progress < 100 || (live.value && !store.value?.is_verified)));

const load = async () => {
  try {
    report.value = (await seller.readiness(store.value.id)).data;
  } catch {
    report.value = null; // the dashboard is still useful without the checklist
  }
};
const run = async (name, call, message) => {
  busy.value = name;
  try {
    await call(store.value.id);
    ui.success(t(message));
    await tenant.refresh();
    await load();
  } catch (e) {
    ui.error(errorMessage(e));
  } finally {
    busy.value = '';
  }
};
const publish = () => run('publish', seller.publishStore, 'ready.published');
const verify = () => run('verify', seller.requestVerification, 'ready.verifySent');

onMounted(() => store.value && canManage.value && load());
</script>

<template>
  <section v-if="show && store" class="card mb-6 p-5">
    <div class="flex flex-wrap items-center justify-between gap-3">
      <h2 class="flex items-center gap-2 font-semibold">
        <Rocket class="h-5 w-5 text-primary-600" /> {{ live ? $t('ready.live') : $t('ready.title') }}
      </h2>
      <button v-if="draft" class="btn btn-primary btn-sm" :disabled="!report.can_publish || !!busy" @click="publish">
        <Spinner v-if="busy === 'publish'" :size="16" /><span v-else>{{ $t('ready.publish') }}</span>
      </button>
      <RouterLink v-else-if="live" :to="{ name: 'store', params: { slug: store.slug } }" class="btn btn-outline btn-sm"><ExternalLink class="h-4 w-4" /> {{ $t('ready.view') }}</RouterLink>
    </div>

    <template v-if="report.progress < 100">
      <div class="mt-4 h-2 overflow-hidden rounded-full bg-slate-100" role="progressbar" :aria-valuenow="report.progress" aria-valuemin="0" aria-valuemax="100" :aria-label="$t('ready.title')">
        <div class="h-full rounded-full bg-primary-600 transition-all" :style="{ width: `${report.progress}%` }"></div>
      </div>
      <p class="mt-1.5 text-xs text-muted">{{ $t('ready.progress', { n: report.progress }) }}</p>
      <ul class="mt-3 grid gap-x-6 sm:grid-cols-2 xl:grid-cols-4">
        <li v-for="step in report.steps" :key="step.key">
          <component :is="step.done ? 'span' : 'RouterLink'" :to="step.done ? undefined : link(step.key)" class="flex min-h-[40px] items-center gap-2 text-sm" :class="step.done ? 'text-muted' : 'font-medium text-ink hover:text-primary-600'">
            <Check v-if="step.done" class="h-4 w-4 shrink-0 text-emerald-600" />
            <Circle v-else class="h-4 w-4 shrink-0 text-slate-300" />
            {{ $t('ready.steps.' + step.key) }}
            <span v-if="step.required && !step.done" class="chip border-0 bg-primary-50 px-2 text-primary-700">{{ $t('ready.required') }}</span>
          </component>
        </li>
      </ul>
    </template>

    <div v-if="live && !store.is_verified" class="mt-4 flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 pt-4">
      <div class="flex max-w-2xl items-start gap-2 text-sm">
        <BadgeCheck class="mt-0.5 h-5 w-5 shrink-0 text-accent-deep" />
        <p><span class="font-semibold">{{ $t('ready.verifyTitle') }}.</span> <span class="text-muted">{{ $t('ready.verifyText') }}</span></p>
      </div>
      <span v-if="store.verification_requested_at" class="chip border-amber-200 bg-amber-50 text-amber-700">{{ $t('ready.verifyPending') }}</span>
      <button v-else-if="tenant.canDeleteStore" class="btn btn-outline btn-sm" :disabled="!!busy" @click="verify">
        <Spinner v-if="busy === 'verify'" :size="16" /><span v-else>{{ $t('ready.verifyAsk') }}</span>
      </button>
    </div>
  </section>
</template>
