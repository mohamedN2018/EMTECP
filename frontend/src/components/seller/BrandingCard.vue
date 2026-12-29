<script setup>
import { ref, reactive, computed } from 'vue';
import { Palette } from 'lucide-vue-next';
import FormField from '@/components/ui/FormField.vue';
import ImageDrop from '@/components/ui/ImageDrop.vue';
import Spinner from '@/components/ui/Spinner.vue';
import { useTenantStore } from '@/stores/tenant';
import { useUiStore } from '@/stores/ui';
import { seller } from '@/services/seller';
import { errorMessage } from '@/services/http';
import { t } from '@/i18n';

// Everything shoppers see on the store's public page.
const tenant = useTenantStore();
const ui = useUiStore();
const store = computed(() => tenant.active);
const editable = computed(() => tenant.canManageMembers);

const FIELDS = ['tagline', 'tagline_en', 'city', 'accent_color', 'shipping_policy', 'return_policy'];
const form = reactive(Object.fromEntries(FIELDS.map((f) => [f, store.value?.[f] || ''])));
form.accent_color ||= '#E60000';
const progress = reactive({ logo: 0, banner: 0 });
const saving = ref(false);

const upload = async (field, file) => {
  progress[field] = 1;
  try {
    await seller.uploadBranding(store.value.id, { [field]: file }, (n) => (progress[field] = Math.min(99, n)));
    await tenant.refresh();
    ui.success(t('brandSettings.saved'));
  } catch (e) {
    ui.error(errorMessage(e));
  } finally {
    progress[field] = 0;
  }
};
const remove = async (field) => {
  try {
    await seller.deleteBranding(store.value.id, field);
    await tenant.refresh();
    ui.success(t('brandSettings.removed'));
  } catch (e) {
    ui.error(errorMessage(e));
  }
};
const save = async () => {
  saving.value = true;
  try {
    await seller.updateStore(store.value.id, { ...form });
    await tenant.refresh();
    ui.success(t('settingsPage.profileSaved'));
  } catch (e) {
    ui.error(errorMessage(e));
  } finally {
    saving.value = false;
  }
};
</script>

<template>
  <section id="brand" class="card scroll-mt-24 p-6">
    <h2 class="mb-4 flex items-center gap-2 font-semibold"><Palette class="h-5 w-5 text-primary-600" /> {{ $t('brandSettings.title') }}</h2>
    <div class="grid items-start gap-5 sm:grid-cols-[160px_1fr]">
      <ImageDrop :label="$t('launch.logo')" :hint="$t('launch.logoHint')" :width="512" :height="512" :src="store?.logo || ''" :progress="progress.logo" :disabled="!editable" @select="upload('logo', $event)" @remove="remove('logo')" />
      <ImageDrop :label="$t('launch.banner')" :hint="$t('launch.bannerHint')" :width="1600" :height="640" :src="store?.banner || ''" :progress="progress.banner" :disabled="!editable" class="sm:max-w-xl" @select="upload('banner', $event)" @remove="remove('banner')" />
    </div>
    <form class="mt-6 grid gap-4 md:grid-cols-2" @submit.prevent="save">
      <FormField v-model="form.tagline" :label="$t('launch.tagline')" :hint="$t('launch.taglineHint')" maxlength="160" />
      <FormField v-model="form.tagline_en" :label="`${$t('launch.tagline')} (English)`" maxlength="160" />
      <FormField v-model="form.city" :label="$t('launch.city')" />
      <label class="block">
        <span class="label">{{ $t('launch.accent') }}</span>
        <span class="flex items-center gap-3">
          <input v-model="form.accent_color" type="color" class="h-11 w-16 cursor-pointer rounded-lg border border-slate-200 bg-white p-1" />
          <span class="text-sm text-muted" dir="ltr">{{ form.accent_color }}</span>
        </span>
      </label>
      <label class="block">
        <span class="label">{{ $t('launch.shippingPolicy') }}</span>
        <textarea v-model="form.shipping_policy" rows="4" class="input" :placeholder="$t('launch.shippingSample')"></textarea>
      </label>
      <label class="block">
        <span class="label">{{ $t('launch.returnPolicy') }}</span>
        <textarea v-model="form.return_policy" rows="4" class="input" :placeholder="$t('launch.returnSample')"></textarea>
      </label>
      <div v-if="editable" class="md:col-span-2">
        <button type="submit" class="btn btn-primary" :disabled="saving"><Spinner v-if="saving" :size="18" /><span v-else>{{ $t('common.save') }}</span></button>
      </div>
    </form>
  </section>
</template>
