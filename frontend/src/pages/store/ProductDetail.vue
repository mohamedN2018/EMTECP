<script setup>
import { ref, computed, watch } from 'vue';
import { useRoute } from 'vue-router';
import { BadgeCheck, Check, ChevronRight, Heart, Info, Minus, Plus, RotateCcw, ShoppingCart, Truck } from 'lucide-vue-next';
import StarRating from '@/components/ui/StarRating.vue';
import ProductCarousel from '@/components/ProductCarousel.vue';
import Spinner from '@/components/ui/Spinner.vue';
import EmptyState from '@/components/ui/EmptyState.vue';
import { storefront } from '@/services/storefront';
import { shop } from '@/services/shop';
import { useAddToCart } from '@/composables/useAddToCart';
import { useWishlist } from '@/composables/useWishlist';
import { useAuthStore } from '@/stores/auth';
import { useUiStore } from '@/stores/ui';
import { productImage, storeLogo, onImgError, money, discountPercent } from '@/utils/media';
import { setSeo } from '@/utils/seo';
import { errorMessage } from '@/services/http';
import { pushRecentlyViewed } from '@/utils/recent';
import { t } from '@/i18n';

const route = useRoute();
const auth = useAuthStore();
const ui = useUiStore();
const { add, adding } = useAddToCart();
const { add: saveWishlist, saving: wishSaving } = useWishlist();

const reviewForm = ref({ rating: 5, title: '', body: '' });
const submittingReview = ref(false);

const submitReview = async () => {
  if (!auth.isAuthenticated) {
    ui.info(t('product.signInReviewToast'));
    return;
  }
  submittingReview.value = true;
  try {
    await shop.createReview(
      { 'X-Store-Id': product.value.store },
      {
        product_id: product.value.id,
        rating: reviewForm.value.rating,
        title: reviewForm.value.title,
        body: reviewForm.value.body
      }
    );
    ui.success(t('product.reviewSubmitted'));
    reviewForm.value = { rating: 5, title: '', body: '' };
  } catch (e) {
    // Reviews are limited to buyers who have received the product.
    if (e?.response?.data?.error_code === 'not_purchased') {
      ui.error(t('product.reviewNeedPurchase'));
    } else {
      ui.error(errorMessage(e));
    }
  } finally {
    submittingReview.value = false;
  }
};

const product = ref(null);
const reviews = ref([]);
const summary = ref(null);
const related = ref([]);
const recommended = ref([]);
const loading = ref(true);

const store = ref(null);
const notFound = ref(false);
const selectedVariant = ref(null);
const qty = ref(1);
const activeImage = ref(0);

const gallery = computed(() => {
  if (!product.value) return [];
  const name = product.value.name;
  // Real seller-uploaded gallery is authoritative — show exactly those photos
  // (with their alt text), never fake "other angles" from a stock service.
  const real = product.value.images || [];
  if (real.length) return real.map((x) => ({ src: x.image, alt: x.alt || name }));
  // No uploaded images yet → a single neutral placeholder (no fake stock photos).
  return [{ src: productImage(product.value, 800, 600), alt: name }];
});

const currency = computed(() => product.value?.currency || '');
const price = computed(() => selectedVariant.value?.price ?? product.value?.price);
const compareAt = computed(() => selectedVariant.value?.compare_at_price);
const off = computed(() => discountPercent(price.value, compareAt.value));
const inStock = computed(() => selectedVariant.value?.in_stock !== false);

// Cap the order quantity to what's actually in stock. `available` is null for
// untracked variants (unlimited); otherwise it's the exact sellable count.
const available = computed(() => {
  const a = selectedVariant.value?.available;
  return a == null ? null : Math.max(Number(a) || 0, 0);
});
const maxQty = computed(() => (available.value == null ? Infinity : available.value));
const atMax = computed(() => qty.value >= maxQty.value);
const incQty = () => {
  if (qty.value < maxQty.value) qty.value += 1;
};
// A "only N left" nudge when stock is limited/running low.
const lowStock = computed(() => available.value != null && available.value > 0 && available.value <= 10);
// Keep the chosen quantity within the available range when the variant changes.
watch(selectedVariant, () => {
  if (qty.value > maxQty.value) qty.value = Math.max(1, maxQty.value);
});

// Title, sharing tags and schema.org data for search engines.
const describe = () => {
  const p = product.value;
  setSeo({
    title: p.name,
    description: p.description,
    image: p.image,
    type: 'product',
    jsonLd: {
      '@context': 'https://schema.org',
      '@type': 'Product',
      name: p.name,
      description: p.description || undefined,
      image: (p.images || []).map((x) => new URL(x.image, window.location.origin).href),
      sku: selectedVariant.value?.sku,
      ...(p.review_count ? { aggregateRating: { '@type': 'AggregateRating', ratingValue: p.rating, reviewCount: p.review_count } } : {}),
      offers: {
        '@type': 'Offer',
        price: price.value,
        priceCurrency: p.currency,
        availability: `https://schema.org/${inStock.value ? 'InStock' : 'OutOfStock'}`,
        seller: { '@type': 'Organization', name: p.store_name || p.store_slug }
      }
    }
  });
};

const load = async (id) => {
  loading.value = true;
  notFound.value = false;
  activeImage.value = 0;
  qty.value = 1;
  store.value = null;
  related.value = [];
  recommended.value = [];
  try {
    const res = await storefront.product(id);
    product.value = res.data;
    pushRecentlyViewed(product.value);
    const variants = product.value.variants || [];
    selectedVariant.value = variants.find((v) => v.is_default) || variants[0] || null;
    describe();
    loading.value = false;
    // The rest fills in below the fold; a failure there must not hide the product.
    const [rev, rel, rec, shopInfo] = await Promise.allSettled([
      storefront.productReviews(id),
      storefront.products({ store: product.value.store_slug, page_size: 11 }),
      storefront.products({ page_size: 24, sort: 'rating', in_stock: 1 }),
      storefront.store(product.value.store_slug)
    ]);
    const rows = (r) => (r.status === 'fulfilled' ? r.value.data?.results || r.value.data || [] : []);
    reviews.value = rows(rev);
    summary.value = rev.status === 'fulfilled' ? rev.value.data?.summary : null;
    related.value = rows(rel).filter((x) => x.id !== id).slice(0, 10);
    recommended.value = rows(rec).filter((x) => x.id !== id && x.store_slug !== product.value?.store_slug).slice(0, 10);
    store.value = shopInfo.status === 'fulfilled' ? shopInfo.value.data : null;
  } catch {
    notFound.value = true;
  } finally {
    loading.value = false;
  }
};

const addToCart = () => add(product.value, { variant: selectedVariant.value, quantity: Math.min(qty.value, maxQty.value) });

watch(() => route.params.id, (id) => id && load(id), { immediate: true });
</script>

<template>
  <div class="container pt-5">
    <div v-if="loading" class="grid gap-10 lg:grid-cols-[1.1fr_1fr]" aria-busy="true">
      <div class="skeleton aspect-square rounded-3xl"></div>
      <div class="space-y-4 pt-4"><div class="skeleton h-4 w-1/4 rounded"></div><div class="skeleton h-9 w-3/4 rounded"></div><div class="skeleton h-10 w-1/3 rounded"></div><div class="skeleton h-28 rounded-2xl"></div></div>
    </div>

    <EmptyState v-else-if="notFound" :title="$t('product.notFound')" :message="$t('product.notFoundMsg')">
      <RouterLink :to="{ name: 'products' }" class="btn btn-primary btn-sm">{{ $t('product.browseProducts') }}</RouterLink>
    </EmptyState>

    <template v-else-if="product">
      <nav aria-label="breadcrumb" class="mb-5 flex min-w-0 items-center gap-1.5 text-sm text-muted">
        <RouterLink :to="{ name: 'home' }" class="shrink-0 text-muted hover:text-primary-600">{{ $t('nav.home') }}</RouterLink>
        <ChevronRight class="h-3.5 w-3.5 shrink-0 rtl:rotate-180" />
        <RouterLink :to="{ name: 'store', params: { slug: product.store_slug } }" class="shrink-0 text-muted hover:text-primary-600">{{ product.store_name || product.store_slug }}</RouterLink>
        <ChevronRight class="h-3.5 w-3.5 shrink-0 rtl:rotate-180" />
        <span class="truncate text-ink" aria-current="page">{{ product.name }}</span>
      </nav>

      <div class="grid gap-8 lg:grid-cols-[1.1fr_1fr] lg:gap-14">
        <!-- Gallery -->
        <div>
          <div class="overflow-hidden rounded-3xl bg-lightbg">
            <img :src="gallery[activeImage]?.src" :alt="gallery[activeImage]?.alt || product.name" fetchpriority="high" class="aspect-square w-full object-cover" @error="onImgError" />
          </div>
          <div v-if="gallery.length > 1" class="hero-scroll mt-3 flex gap-3 overflow-x-auto p-1">
            <button v-for="(g, i) in gallery" :key="i" class="h-20 w-20 shrink-0 overflow-hidden rounded-xl ring-2" :class="i === activeImage ? 'ring-primary-600' : 'ring-transparent hover:ring-slate-300'" :aria-label="`${product.name} ${i + 1}`" :aria-current="i === activeImage" @click="activeImage = i">
              <img :src="g.src" alt="" class="h-full w-full object-cover" @error="onImgError" />
            </button>
          </div>
        </div>

        <!-- Buy box -->
        <div class="lg:sticky lg:top-44 lg:self-start">
          <h1 class="font-heading text-2xl font-extrabold leading-snug text-ink lg:text-[32px]">{{ product.name }}</h1>
          <a href="#reviews" class="mt-3 inline-flex text-ink"><StarRating v-if="product.review_count" :value="Number(product.rating || 0)" :count="product.review_count" /><span v-else class="text-sm text-muted">{{ $t('market.noReviews') }}</span></a>

          <div class="mt-5 flex flex-wrap items-baseline gap-x-3 gap-y-1">
            <span class="font-heading text-4xl font-extrabold text-ink">{{ money(price, currency) }}</span>
            <template v-if="off"><del class="text-lg text-muted">{{ money(compareAt, currency) }}</del><span class="rounded-full bg-primary-600 px-3 py-1 text-sm font-bold text-white">{{ $t('market.save', { n: off }) }}</span></template>
          </div>

          <div v-if="product.variants?.length > 1" class="mt-6">
            <p class="label">{{ $t('product.options') }}</p>
            <div class="flex flex-wrap gap-2">
              <button v-for="v in product.variants" :key="v.id" class="rounded-xl border-2 px-4 py-2 text-sm font-semibold disabled:text-slate-400 disabled:line-through" :class="selectedVariant?.id === v.id ? 'border-primary-600 text-primary-700' : 'border-slate-200 text-ink hover:border-slate-400'" :disabled="v.in_stock === false" @click="selectedVariant = v">{{ v.name || v.sku }}</button>
            </div>
          </div>

          <p class="mt-6 flex items-center gap-1.5 text-sm font-semibold" :class="inStock ? 'text-emerald-700' : 'text-secondary-600'"><Check v-if="inStock" class="h-4 w-4" /> {{ inStock ? $t('product.inStock') : $t('product.unavailable') }}</p>
          <div class="mt-3 flex flex-wrap items-center gap-3">
            <div class="inline-flex items-center rounded-full border border-slate-300">
              <button class="grid h-12 w-12 place-items-center rounded-full hover:bg-lightbg disabled:opacity-40" :aria-label="$t('common.remove')" :disabled="qty <= 1" @click="qty--"><Minus class="h-4 w-4" /></button>
              <span class="w-9 text-center font-bold" aria-live="polite">{{ qty }}</span>
              <button class="grid h-12 w-12 place-items-center rounded-full hover:bg-lightbg disabled:opacity-40" :aria-label="$t('common.add')" :disabled="atMax" @click="incQty"><Plus class="h-4 w-4" /></button>
            </div>
            <button class="btn btn-primary h-12 min-w-[200px] flex-1 text-base" :disabled="!inStock || adding === product.id" @click="addToCart"><ShoppingCart class="h-5 w-5" /> {{ inStock ? $t('product.addToCart') : $t('product.outOfStock') }}</button>
            <button class="grid h-12 w-12 place-items-center rounded-full border border-slate-300 text-ink hover:border-primary-600 hover:text-primary-600 disabled:opacity-50" :aria-label="$t('product.wishlist')" :title="$t('product.wishlist')" :disabled="wishSaving === product.id" @click="saveWishlist(product, { variant: selectedVariant })"><Heart class="h-5 w-5" /></button>
          </div>
          <p v-if="inStock && available != null && (atMax || lowStock)" class="mt-3 flex items-center gap-1.5 text-sm font-medium text-secondary-600"><Info class="h-4 w-4 shrink-0" /> {{ atMax ? $t('product.maxQtyReached', { n: available }) : $t('product.onlyLeft', { n: available }) }}</p>

          <!-- Seller -->
          <div class="mt-8 rounded-2xl border border-slate-200 p-5">
            <RouterLink :to="{ name: 'store', params: { slug: product.store_slug } }" class="group flex items-center gap-3 text-ink">
              <img :src="storeLogo(store || { name: product.store_name })" alt="" width="52" height="52" class="h-[52px] w-[52px] rounded-xl object-cover" @error="onImgError" />
              <span class="min-w-0 flex-1">
                <span class="text-xs text-muted">{{ $t('market.sellerLabel') }}</span>
                <span class="flex items-center gap-1 font-bold group-hover:text-primary-600"><span class="truncate">{{ product.store_name || product.store_slug }}</span><BadgeCheck v-if="product.store_verified" class="h-4 w-4 shrink-0 text-accent-deep dark:text-accent" :aria-label="$t('market.verified')" /></span>
              </span>
              <ChevronRight class="h-5 w-5 text-muted rtl:rotate-180" />
            </RouterLink>
            <dl v-if="store" class="mt-4 space-y-3 border-t border-slate-200 pt-4 text-sm">
              <div class="flex gap-3"><Truck class="mt-0.5 h-5 w-5 shrink-0 text-primary-600" /><div><dt class="font-bold text-ink">{{ $t('market.store.shipping') }}</dt><dd class="leading-6 text-muted">{{ store.shipping_policy || $t('market.store.noPolicy') }}</dd></div></div>
              <div class="flex gap-3"><RotateCcw class="mt-0.5 h-5 w-5 shrink-0 text-primary-600" /><div><dt class="font-bold text-ink">{{ $t('market.store.returns') }}</dt><dd class="leading-6 text-muted">{{ store.return_policy || $t('market.store.noPolicy') }}</dd></div></div>
            </dl>
          </div>
        </div>
      </div>

      <section class="mt-14 max-w-[70ch]">
        <h2 class="section-title">{{ $t('product.description') }}</h2>
        <p class="mt-4 whitespace-pre-line text-lg leading-8 text-muted">{{ product.description || $t('product.noDescription') }}</p>
      </section>

      <!-- Reviews -->
      <section id="reviews" class="mt-14 scroll-mt-44">
        <h2 class="section-title">{{ $t('product.reviews') }} ({{ summary?.count || 0 }})</h2>
        <div class="mt-6 grid gap-8 lg:grid-cols-[300px_1fr] lg:gap-14">
          <div>
            <template v-if="summary?.count">
              <div class="flex items-center gap-4"><span class="font-heading text-5xl font-extrabold text-ink">{{ summary.average_rating.toFixed(1) }}</span><div><StarRating :value="summary.average_rating" /><p class="text-sm text-muted">{{ $t('market.reviews', { n: summary.count }) }}</p></div></div>
              <div class="mt-5 space-y-2">
                <div v-for="n in [5, 4, 3, 2, 1]" :key="n" class="flex items-center gap-3 text-sm text-muted">
                  <span class="w-3">{{ n }}</span>
                  <div class="h-2 flex-1 overflow-hidden rounded-full bg-slate-100"><div class="h-full rounded-full bg-amber-400" :style="{ width: `${((summary.distribution[n] || 0) / summary.count) * 100}%` }"></div></div>
                  <span class="w-5">{{ summary.distribution[n] || 0 }}</span>
                </div>
              </div>
            </template>
            <div class="mt-6 rounded-2xl bg-lightbg p-5">
              <h3 class="mb-3 font-bold text-ink">{{ $t('product.writeReview') }}</h3>
              <form v-if="auth.isAuthenticated" class="space-y-3" @submit.prevent="submitReview">
                <div class="flex items-center gap-3"><span class="text-sm text-muted">{{ $t('product.yourRating') }}</span><StarRating :value="reviewForm.rating" editable :size="22" @update:value="reviewForm.rating = $event" /></div>
                <input v-model="reviewForm.title" class="input" :placeholder="$t('product.reviewTitle')" :aria-label="$t('product.reviewTitle')" maxlength="150" />
                <textarea v-model="reviewForm.body" rows="3" class="input" :placeholder="$t('product.reviewBody')" :aria-label="$t('product.reviewBody')"></textarea>
                <button type="submit" class="btn btn-primary btn-sm" :disabled="submittingReview"><Spinner v-if="submittingReview" :size="16" /><span v-else>{{ $t('product.submitReview') }}</span></button>
              </form>
              <p v-else class="text-sm text-muted"><RouterLink :to="{ name: 'login', query: { redirect: route.fullPath } }" class="font-semibold text-primary-600 hover:underline">{{ $t('product.signInToReview') }}</RouterLink> {{ $t('product.toWriteReview') }}</p>
            </div>
          </div>
          <div>
            <div v-if="reviews.length" class="divide-y divide-slate-200">
              <article v-for="r in reviews" :key="r.id" class="py-5 first:pt-0">
                <div class="flex items-center gap-3"><StarRating :value="r.rating" :size="15" /><span v-if="r.is_verified_purchase" class="flex items-center gap-1 text-xs font-semibold text-emerald-700"><Check class="h-3.5 w-3.5" /> {{ $t('product.verified') }}</span></div>
                <h3 v-if="r.title" class="mt-2 font-bold text-ink">{{ r.title }}</h3>
                <p class="mt-1 leading-7 text-muted">{{ r.body }}</p>
              </article>
            </div>
            <EmptyState v-else :title="$t('product.noReviews')" :message="$t('product.noReviewsMsg')" />
          </div>
        </div>
      </section>

      <div class="mt-14 space-y-14">
        <ProductCarousel :title="$t('market.sameStore')" :products="related" :adding-id="adding" :link="{ name: 'store', params: { slug: product.store_slug } }" @add="add" />
        <ProductCarousel :title="$t('market.youMayLike')" :products="recommended" :adding-id="adding" @add="add" />
      </div>
    </template>
  </div>
</template>
