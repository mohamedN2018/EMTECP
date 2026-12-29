<script setup>
import { ref, computed, reactive, onBeforeUnmount } from 'vue';
import { ImagePlus, Trash2 } from 'lucide-vue-next';
import Modal from '@/components/ui/Modal.vue';
import { t } from '@/i18n';

// Pick or drop a picture, frame it (drag + zoom) and emit the cropped file.
const props = defineProps({
  label: { type: String, default: '' },
  hint: { type: String, default: '' },
  width: { type: Number, default: 1024 }, // output size
  height: { type: Number, default: 1024 },
  src: { type: String, default: '' }, // picture already saved
  progress: { type: Number, default: 0 }, // 1-99 while uploading
  disabled: { type: Boolean, default: false }
});
const emit = defineEmits(['select', 'remove']);

const MAX_BYTES = 5 * 1024 * 1024;
const TYPES = ['image/jpeg', 'image/png', 'image/webp'];

const input = ref(null);
const over = ref(false);
const error = ref('');
const warning = ref('');
const cropping = ref(false);
const frame = ref(null);
const source = ref('');
let image = null;
const view = reactive({ zoom: 1, x: 0, y: 0 }); // x/y: picture centre offset, as a share of the frame

const ratio = computed(() => props.width / props.height);
const busy = computed(() => props.progress > 0 && props.progress < 100);

const choose = () => !props.disabled && !busy.value && input.value?.click();
const accept = (file) => {
  error.value = '';
  warning.value = '';
  if (!file) return;
  if (!TYPES.includes(file.type)) return void (error.value = t('upload.badType'));
  if (file.size > MAX_BYTES) return void (error.value = t('upload.tooBig'));
  const url = URL.createObjectURL(file);
  const img = new Image();
  img.onload = () => {
    if (source.value) URL.revokeObjectURL(source.value);
    image = img;
    source.value = url;
    Object.assign(view, { zoom: 1, x: 0, y: 0 });
    if (img.naturalWidth < props.width / 2 || img.naturalHeight < props.height / 2) {
      warning.value = t('upload.small', { w: img.naturalWidth, h: img.naturalHeight });
    }
    cropping.value = true;
  };
  img.onerror = () => {
    URL.revokeObjectURL(url);
    error.value = t('upload.badType');
  };
  img.src = url;
};
const onInput = (e) => {
  accept(e.target.files?.[0]);
  e.target.value = ''; // picking the same file again must fire "change"
};
const onDrop = (e) => {
  over.value = false;
  if (!props.disabled && !busy.value) accept(e.dataTransfer?.files?.[0]);
};

// Size of the picture relative to the frame when it covers it, times the zoom.
const cover = () => {
  const imageRatio = image ? image.naturalWidth / image.naturalHeight : 1;
  const wide = imageRatio > ratio.value;
  return {
    w: (wide ? imageRatio / ratio.value : 1) * view.zoom,
    h: (wide ? 1 : ratio.value / imageRatio) * view.zoom
  };
};
const clamp = () => {
  const { w, h } = cover();
  view.x = Math.min((w - 1) / 2, Math.max(-(w - 1) / 2, view.x));
  view.y = Math.min((h - 1) / 2, Math.max(-(h - 1) / 2, view.y));
};
const style = computed(() => {
  const { w, h } = cover();
  return {
    width: `${w * 100}%`,
    height: `${h * 100}%`,
    left: `${(0.5 + view.x - w / 2) * 100}%`,
    top: `${(0.5 + view.y - h / 2) * 100}%`
  };
});
let drag = null;
const onDown = (e) => {
  drag = { x: e.clientX, y: e.clientY, vx: view.x, vy: view.y };
  e.currentTarget.setPointerCapture(e.pointerId);
};
const onMove = (e) => {
  if (!drag) return;
  const box = frame.value.getBoundingClientRect();
  view.x = drag.vx + (e.clientX - drag.x) / box.width;
  view.y = drag.vy + (e.clientY - drag.y) / box.height;
  clamp();
};
const onUp = () => (drag = null);
const nudge = (dx, dy) => {
  view.x += dx;
  view.y += dy;
  clamp();
};

const finish = () => {
  const canvas = document.createElement('canvas');
  canvas.width = props.width;
  canvas.height = props.height;
  const { w, h } = cover();
  canvas
    .getContext('2d')
    .drawImage(
      image,
      (0.5 + view.x - w / 2) * props.width,
      (0.5 + view.y - h / 2) * props.height,
      w * props.width,
      h * props.height
    );
  // PNG keeps a transparent logo transparent; the server converts to WebP.
  canvas.toBlob(
    (blob) => {
      if (!blob) return void (error.value = t('upload.badType'));
      emit('select', new File([blob], blob.type === 'image/webp' ? 'image.webp' : 'image.png', { type: blob.type }));
      cropping.value = false;
    },
    'image/webp',
    0.9
  );
};
onBeforeUnmount(() => source.value && URL.revokeObjectURL(source.value));
</script>

<template>
  <div>
    <p v-if="label" class="label">{{ label }}</p>
    <div
      class="relative overflow-hidden rounded-2xl border-2 border-dashed transition"
      :class="[over ? 'border-primary-600 bg-primary-50' : 'border-slate-300 bg-lightbg hover:border-slate-400', { 'opacity-60': disabled }]"
      :style="{ aspectRatio: String(ratio) }"
      @dragover.prevent="over = true"
      @dragleave.prevent="over = false"
      @drop.prevent="onDrop"
    >
      <img v-if="src" :src="src" alt="" class="absolute inset-0 h-full w-full object-cover" />
      <button v-else type="button" class="absolute inset-0 flex flex-col items-center justify-center gap-1.5 p-3 text-center" :disabled="disabled" @click="choose">
        <ImagePlus class="h-6 w-6 text-primary-600" />
        <span class="text-sm font-semibold text-ink">{{ $t('upload.drop') }}</span>
        <span class="text-xs text-muted">{{ hint || $t('upload.types') }}</span>
      </button>
      <div v-if="busy" class="absolute inset-x-0 bottom-0 bg-coal/85 p-2 text-center text-xs font-semibold text-white" role="status">
        {{ $t('upload.uploading', { n: progress }) }}
        <span class="mt-1 block h-1 overflow-hidden rounded-full bg-white/25"><span class="block h-full bg-accent transition-all" :style="{ width: `${progress}%` }"></span></span>
      </div>
    </div>
    <div v-if="src && !disabled" class="mt-2 flex gap-2">
      <button type="button" class="btn btn-outline btn-sm" :disabled="busy" @click="choose">{{ $t('upload.change') }}</button>
      <button type="button" class="btn btn-ghost btn-sm" :disabled="busy" @click="emit('remove')"><Trash2 class="h-3.5 w-3.5" /> {{ $t('upload.remove') }}</button>
    </div>
    <p v-if="error" class="mt-2 text-sm text-rose-600" role="alert">{{ error }}</p>
    <input ref="input" type="file" accept="image/jpeg,image/png,image/webp" class="hidden" :aria-label="label" @change="onInput" />

    <Modal v-model="cropping" :title="$t('upload.crop')" size="lg">
      <div
        ref="frame"
        class="relative mx-auto max-h-[55vh] w-full cursor-move touch-none select-none overflow-hidden rounded-xl bg-lightbg"
        :style="{ aspectRatio: String(ratio), maxWidth: `calc(55vh * ${ratio})` }"
        tabindex="0"
        :aria-label="$t('upload.dragHint')"
        @pointerdown="onDown"
        @pointermove="onMove"
        @pointerup="onUp"
        @pointercancel="onUp"
        @keydown.left.prevent="nudge(-0.02, 0)"
        @keydown.right.prevent="nudge(0.02, 0)"
        @keydown.up.prevent="nudge(0, -0.02)"
        @keydown.down.prevent="nudge(0, 0.02)"
      >
        <img v-if="source" :src="source" alt="" draggable="false" class="pointer-events-none absolute max-w-none" :style="style" />
      </div>
      <label class="mt-4 flex items-center gap-3 text-sm text-ink">
        {{ $t('upload.zoom') }}
        <input v-model.number="view.zoom" type="range" min="1" max="3" step="0.01" class="flex-1 accent-primary-600" @input="clamp" />
      </label>
      <p class="mt-2 text-sm text-muted">{{ $t('upload.dragHint') }}</p>
      <p v-if="warning" class="mt-2 text-sm text-amber-700">{{ warning }}</p>
      <template #footer>
        <div class="flex justify-end gap-2">
          <button type="button" class="btn btn-ghost" @click="cropping = false">{{ $t('common.cancel') }}</button>
          <button type="button" class="btn btn-primary" @click="finish">{{ $t('upload.useImage') }}</button>
        </div>
      </template>
    </Modal>
  </div>
</template>
