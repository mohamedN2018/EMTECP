<script setup>
import { ref, reactive, computed, watch, onMounted, onBeforeUnmount } from 'vue';
import { useRouter } from 'vue-router';
import { ArrowLeft, ArrowRight, Check, FileSpreadsheet, LayoutDashboard, Loader2, Plus } from 'lucide-vue-next';
import FormField from '@/components/ui/FormField.vue';
import ImageDrop from '@/components/ui/ImageDrop.vue';
import StorePreview from '@/components/seller/StorePreview.vue';
import { seller } from '@/services/seller';
import { errorMessage } from '@/services/http';
import { useAuthStore } from '@/stores/auth';
import { useTenantStore } from '@/stores/tenant';
import { useUiStore } from '@/stores/ui';
import { TYPE_ICONS } from '@/utils/storeTypes';
import { t, locale } from '@/i18n';

const STEPS = ['type', 'identity', 'look', 'delivery'];
const DRAFT_KEY = 'open_store_draft';

const router = useRouter();
const auth = useAuthStore();
const tenant = useTenantStore();
const ui = useUiStore();

const ready = ref(false);
const atLimit = ref(false);
const templates = ref([]);
const step = ref(0);
const busy = ref(false);
const created = ref(null);
const errors = reactive({ name: '', slug: '', shipping_price: '' });
const slugState = ref(''); // '', checking, free, taken, invalid
const suggestion = ref('');
const slugEdited = ref(false);
const files = reactive({ logo: null, banner: null });
const previews = reactive({ logo: '', banner: '' });
const form = reactive({
  business_type: 'general', with_starter_categories: true,
  name: '', name_en: '', slug: '', tagline: '', description: '', city: '', phone: '',
  accent_color: '#E60000', shipping_price: '', shipping_free_over: '', shipping_policy: '', return_policy: ''
});

const template = computed(() => templates.value.find((x) => x.key === form.business_type));
const label = (item) => (locale.value === 'en' ? item.label_en || item.label : item.label);
const catLabel = (c) => (Array.isArray(c) ? c[locale.value === 'en' ? 1 : 0] : locale.value === 'en' ? c.name_en || c.name : c.name);
const previewCats = computed(() => (form.with_starter_categories ? (template.value?.categories || []).map(catLabel) : []));

const pickType = (item) => {
  form.business_type = item.key;
  form.accent_color = item.accent_color;
};

// --- Address (slug): follows the name until the seller edits it ---
let timer = null;
let request = 0;
const checkSlug = (params) => {
  clearTimeout(timer);
  slugState.value = 'checking';
  const mine = ++request;
  timer = setTimeout(async () => {
    try {
      const { data } = await seller.checkSlug(params);
      if (mine !== request) return; // a newer check is on its way
      if (params.name) {
        form.slug = data.suggestion || data.slug;
        slugState.value = 'free';
      } else {
        slugState.value = data.available ? 'free' : 'taken';
        suggestion.value = data.suggestion || '';
      }
    } catch {
      if (mine === request) slugState.value = '';
    }
  }, 350);
};
watch([() => form.name, () => form.name_en], () => {
  errors.name = '';
  const source = form.name_en.trim() || form.name.trim();
  if (!slugEdited.value && source) checkSlug({ name: source });
});
const onSlug = (value) => {
  form.slug = value.toLowerCase().replace(/\s+/g, '-');
  slugEdited.value = true;
  errors.slug = '';
  if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(form.slug)) {
    clearTimeout(timer);
    request++;
    slugState.value = 'invalid';
  } else checkSlug({ slug: form.slug });
};
const slugHint = computed(
  () =>
    ({
      checking: t('launch.slugChecking'),
      free: t('launch.slugFree'),
      taken: t('launch.slugTaken', { s: suggestion.value }),
      invalid: t('launch.slugInvalid')
    })[slugState.value] || ''
);

const setImage = (field, file) => {
  if (previews[field]) URL.revokeObjectURL(previews[field]);
  files[field] = file;
  previews[field] = file ? URL.createObjectURL(file) : '';
};

const valid = (index) => {
  if (index === 1) {
    errors.name = form.name.trim() ? '' : t('valid.required');
    errors.slug = ['taken', 'invalid'].includes(slugState.value) ? slugHint.value : '';
    return !errors.name && !errors.slug;
  }
  if (index === 3) {
    const price = String(form.shipping_price).trim();
    errors.shipping_price = price === '' ? t('valid.required') : Number(price) >= 0 ? '' : t('valid.number');
    return !errors.shipping_price;
  }
  return true;
};
const go = (next) => {
  if (next > step.value && !valid(step.value)) return;
  step.value = next;
  window.scrollTo({ top: 0, behavior: 'smooth' });
};

const submit = async () => {
  if (!valid(1)) return go(1);
  if (!valid(3)) return;
  busy.value = true;
  try {
    const payload = { ...form, language: 'ar', country: 'EG', timezone: 'Africa/Cairo' };
    payload.shipping_free_over = String(form.shipping_free_over).trim() === '' ? null : form.shipping_free_over;
    const { data } = await seller.createStore(payload);
    if (files.logo || files.banner) {
      try {
        await seller.uploadBranding(data.id, files);
      } catch (e) {
        ui.error(t('launch.brandingFailed', { e: errorMessage(e) }));
      }
    }
    sessionStorage.removeItem(DRAFT_KEY);
    // The account just became a seller: refresh it so the console opens.
    await auth.loadProfile();
    await tenant.refresh();
    tenant.select(data.id);
    created.value = data;
    window.scrollTo({ top: 0 });
  } catch (e) {
    const code = e?.response?.data?.error_code;
    if (code === 'slug_taken') {
      checkSlug({ slug: form.slug });
      go(1);
    } else if (code === 'store_limit_reached') atLimit.value = true;
    ui.error(errorMessage(e));
  } finally {
    busy.value = false;
  }
};

// Text answers survive a refresh or a detour through sign-in (not the pictures).
watch([form, step], () => sessionStorage.setItem(DRAFT_KEY, JSON.stringify({ form, step: step.value, slugEdited: slugEdited.value })), { deep: true });

onMounted(async () => {
  try {
    const draft = JSON.parse(sessionStorage.getItem(DRAFT_KEY) || 'null');
    if (draft) {
      slugEdited.value = true; // restoring the name must not rewrite the address
      Object.assign(form, draft.form);
      step.value = Math.min(STEPS.length - 1, draft.step || 0);
      setTimeout(() => (slugEdited.value = !!draft.slugEdited));
    }
  } catch {
    sessionStorage.removeItem(DRAFT_KEY);
  }
  try {
    templates.value = (await seller.storeTemplates()).data || [];
    if (auth.isAuthenticated) {
      const mine = ((await seller.stores()).data || []).filter((s) => s.owner === auth.user.id);
      atLimit.value = mine.length >= (Number(auth.user.max_stores) || 1);
    }
  } catch (e) {
    ui.error(errorMessage(e));
  } finally {
    ready.value = true;
  }
});
onBeforeUnmount(() => {
  clearTimeout(timer);
  setImage('logo', null);
  setImage('banner', null);
});
</script>

<template>
  <div class="container max-w-6xl py-8 lg:py-12">
    <!-- Done -->
    <section v-if="created" class="mx-auto max-w-xl text-center">
      <span class="mx-auto grid h-16 w-16 place-items-center rounded-full bg-emerald-100 text-emerald-700"><Check class="h-8 w-8" /></span>
      <h1 class="mt-5 text-3xl font-extrabold text-ink">{{ $t('launch.doneTitle', { name: created.name }) }}</h1>
      <p class="mt-2 text-muted">{{ $t('launch.doneText') }}</p>
      <div class="mt-7 grid gap-3 sm:grid-cols-2">
        <RouterLink :to="{ name: 'seller-products', query: { new: 1 } }" class="btn btn-primary btn-lg"><Plus class="h-5 w-5" /> {{ $t('launch.addProduct') }}</RouterLink>
        <RouterLink :to="{ name: 'seller-products', query: { import: 1 } }" class="btn btn-outline btn-lg"><FileSpreadsheet class="h-5 w-5" /> {{ $t('launch.importProducts') }}</RouterLink>
      </div>
      <RouterLink :to="{ name: 'seller-dashboard' }" class="mt-5 inline-flex items-center gap-2 font-semibold text-primary-600 hover:underline"><LayoutDashboard class="h-4 w-4" /> {{ $t('launch.goDashboard') }}</RouterLink>
    </section>

    <div v-else-if="!ready" class="flex min-h-[40vh] items-center justify-center"><Loader2 class="h-7 w-7 animate-spin text-primary-600" /></div>

    <section v-else-if="atLimit" class="mx-auto max-w-lg py-10 text-center">
      <h1 class="text-2xl font-extrabold text-ink">{{ $t('launch.limitTitle') }}</h1>
      <p class="mt-2 text-muted">{{ $t('launch.limitText', { n: auth.user?.max_stores || 1 }) }}</p>
      <RouterLink :to="{ name: 'seller-dashboard' }" class="btn btn-primary mt-6">{{ $t('launch.goDashboard') }}</RouterLink>
    </section>

    <template v-else>
      <h1 class="text-3xl font-extrabold text-ink">{{ $t('launch.title') }}</h1>
      <ol class="mt-5 grid grid-cols-4 gap-2" :aria-label="$t('launch.step', { n: step + 1, total: STEPS.length })">
        <li v-for="(key, i) in STEPS" :key="key">
          <button type="button" class="w-full text-start" :disabled="i > step" :aria-current="i === step ? 'step' : undefined" @click="go(i)">
            <span class="block h-1.5 rounded-full" :class="i <= step ? 'bg-primary-600' : 'bg-slate-200'"></span>
            <span class="mt-2 block truncate text-sm font-semibold" :class="i === step ? 'text-ink' : 'text-muted'">{{ $t(`launch.steps.${key}`) }}</span>
          </button>
        </li>
      </ol>

      <div class="mt-8 grid gap-10 lg:grid-cols-[1fr_320px]">
        <form class="min-w-0" novalidate @submit.prevent="step === STEPS.length - 1 ? submit() : go(step + 1)">
          <!-- 1. Business type -->
          <div v-if="step === 0">
            <h2 class="text-xl font-bold text-ink">{{ $t('launch.typeTitle') }}</h2>
            <p class="mt-1 text-muted">{{ $t('launch.typeText') }}</p>
            <div class="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4" role="radiogroup" :aria-label="$t('launch.typeTitle')">
              <button v-for="item in templates" :key="item.key" type="button" role="radio" :aria-checked="form.business_type === item.key" class="flex flex-col items-start gap-3 rounded-2xl border-2 p-4 text-start" :class="form.business_type === item.key ? 'border-primary-600 bg-primary-50/50' : 'border-slate-200 hover:border-slate-400'" @click="pickType(item)">
                <span class="grid h-11 w-11 place-items-center rounded-xl text-white" :style="{ background: item.accent_color }"><component :is="TYPE_ICONS[item.key] || TYPE_ICONS.general" class="h-5 w-5" /></span>
                <span class="text-sm font-bold text-ink">{{ label(item) }}</span>
              </button>
            </div>
            <label v-if="template?.categories?.length" class="mt-6 flex items-start gap-3 rounded-2xl bg-lightbg p-4">
              <input v-model="form.with_starter_categories" type="checkbox" class="mt-1 h-4 w-4 accent-primary-600" />
              <span><b class="block text-sm text-ink">{{ $t('launch.withCategories') }}</b><span class="text-sm text-muted">{{ template.categories.map(catLabel).join(locale === 'ar' ? '، ' : ', ') }}</span></span>
            </label>
          </div>

          <!-- 2. Identity -->
          <div v-else-if="step === 1" class="space-y-5">
            <h2 class="text-xl font-bold text-ink">{{ $t('launch.identityTitle') }}</h2>
            <div class="grid gap-5 sm:grid-cols-2">
              <FormField id="ws-name" v-model="form.name" :label="$t('launch.name')" :error="errors.name" maxlength="80" autocomplete="organization" />
              <FormField id="ws-name-en" v-model="form.name_en" :label="`${$t('launch.nameEn')} (${$t('launch.optional')})`" maxlength="80" dir="ltr" />
            </div>
            <div>
              <label for="ws-slug" class="label">{{ $t('launch.slug') }}</label>
              <div class="flex overflow-hidden rounded-lg border border-slate-300 focus-within:border-primary-600" dir="ltr">
                <span class="flex items-center bg-lightbg px-3 text-sm text-muted">/store/</span>
                <input id="ws-slug" :value="form.slug" class="w-full min-w-0 bg-white px-3 py-2.5 text-sm text-ink outline-none" maxlength="60" autocomplete="off" @input="onSlug($event.target.value)" />
              </div>
              <p v-if="slugHint" class="mt-1 text-sm" :class="slugState === 'free' ? 'text-emerald-700' : slugState === 'checking' ? 'text-muted' : 'text-rose-600'" aria-live="polite">{{ slugHint }}</p>
            </div>
            <FormField id="ws-tagline" v-model="form.tagline" :label="`${$t('launch.tagline')} (${$t('launch.optional')})`" :hint="$t('launch.taglineHint')" maxlength="160" />
            <div>
              <label for="ws-desc" class="label">{{ $t('launch.description') }} ({{ $t('launch.optional') }})</label>
              <textarea id="ws-desc" v-model="form.description" rows="3" class="input" maxlength="2000"></textarea>
            </div>
            <div class="grid gap-5 sm:grid-cols-2">
              <FormField id="ws-city" v-model="form.city" :label="`${$t('launch.city')} (${$t('launch.optional')})`" maxlength="80" />
              <FormField id="ws-phone" v-model="form.phone" type="tel" :label="`${$t('launch.phone')} (${$t('launch.optional')})`" maxlength="32" dir="ltr" autocomplete="tel" />
            </div>
          </div>

          <!-- 3. Look -->
          <div v-else-if="step === 2" class="space-y-6">
            <div><h2 class="text-xl font-bold text-ink">{{ $t('launch.lookTitle') }}</h2><p class="mt-1 text-muted">{{ $t('launch.skipLook') }}</p></div>
            <div class="grid items-start gap-5 sm:grid-cols-[180px_1fr]">
              <ImageDrop :label="$t('launch.logo')" :hint="$t('launch.logoHint')" :width="512" :height="512" :src="previews.logo" @select="setImage('logo', $event)" @remove="setImage('logo', null)" />
              <ImageDrop :label="$t('launch.banner')" :hint="$t('launch.bannerHint')" :width="1920" :height="768" :src="previews.banner" @select="setImage('banner', $event)" @remove="setImage('banner', null)" />
            </div>
            <label class="flex items-center gap-3 text-sm font-medium text-ink">{{ $t('launch.accent') }} <input v-model="form.accent_color" type="color" class="h-10 w-16 rounded-lg border border-slate-300 bg-white p-1" /></label>
          </div>

          <!-- 4. Delivery -->
          <div v-else class="space-y-5">
            <h2 class="text-xl font-bold text-ink">{{ $t('launch.deliveryTitle') }}</h2>
            <div class="grid gap-5 sm:grid-cols-2">
              <FormField id="ws-ship" v-model="form.shipping_price" type="number" min="0" step="0.01" inputmode="decimal" :label="`${$t('launch.shippingPrice')} (${$t('market.currencyEGP')})`" :error="errors.shipping_price" @update:model-value="errors.shipping_price = ''" />
              <FormField id="ws-free" v-model="form.shipping_free_over" type="number" min="0" step="0.01" inputmode="decimal" :label="`${$t('launch.freeOver')} (${$t('market.currencyEGP')})`" :hint="$t('launch.freeOverHint')" />
            </div>
            <div v-for="p in [['shipping_policy', 'shippingPolicy', 'shippingSample'], ['return_policy', 'returnPolicy', 'returnSample']]" :key="p[0]">
              <div class="flex items-end justify-between"><label :for="`ws-${p[0]}`" class="label">{{ $t(`launch.${p[1]}`) }} ({{ $t('launch.optional') }})</label><button v-if="!form[p[0]]" type="button" class="mb-1 text-sm font-semibold text-primary-600 hover:underline" @click="form[p[0]] = $t(`launch.${p[2]}`)">{{ $t('launch.useSample') }}</button></div>
              <textarea :id="`ws-${p[0]}`" v-model="form[p[0]]" rows="2" class="input" maxlength="2000"></textarea>
            </div>
            <div v-if="!auth.isAuthenticated" class="rounded-2xl border border-slate-200 p-5">
              <h3 class="font-bold text-ink">{{ $t('launch.loginTitle') }}</h3>
              <p class="mt-1 text-sm text-muted">{{ $t('launch.loginText') }}</p>
              <div class="mt-4 flex flex-wrap gap-2">
                <button type="button" class="btn btn-primary" @click="router.push({ name: 'login', query: { redirect: '/open-store' } })">{{ $t('launch.login') }}</button>
                <button type="button" class="btn btn-outline" @click="router.push({ name: 'register', query: { redirect: '/open-store' } })">{{ $t('launch.register') }}</button>
              </div>
            </div>
          </div>

          <div class="mt-8 flex items-center justify-between border-t border-slate-200 pt-5">
            <button v-if="step" type="button" class="btn btn-ghost" @click="go(step - 1)"><ArrowRight class="h-4 w-4 ltr:rotate-180" /> {{ $t('launch.back') }}</button><span v-else></span>
            <button v-if="step < STEPS.length - 1" type="submit" class="btn btn-primary btn-lg">{{ $t('launch.next') }} <ArrowLeft class="h-4 w-4 ltr:rotate-180" /></button>
            <button v-else-if="auth.isAuthenticated" type="submit" class="btn btn-primary btn-lg" :disabled="busy"><Loader2 v-if="busy" class="h-4 w-4 animate-spin" /> {{ busy ? $t('launch.creating') : $t('launch.create') }}</button>
          </div>
        </form>

        <aside class="hidden lg:block">
          <div class="sticky top-44">
            <p class="mb-2 text-sm font-semibold text-muted">{{ $t('launch.preview') }}</p>
            <StorePreview :name="form.name" :tagline="form.tagline" :slug="form.slug" :accent="form.accent_color" :logo="previews.logo" :banner="previews.banner" :categories="previewCats" />
          </div>
        </aside>
      </div>
      <div v-if="step === 2" class="mt-8 lg:hidden">
        <p class="mb-2 text-sm font-semibold text-muted">{{ $t('launch.preview') }}</p>
        <StorePreview :name="form.name" :tagline="form.tagline" :slug="form.slug" :accent="form.accent_color" :logo="previews.logo" :banner="previews.banner" :categories="previewCats" />
      </div>
    </template>
  </div>
</template>
