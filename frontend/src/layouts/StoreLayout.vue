<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue';
import { useRoute, useRouter } from 'vue-router';
import {
  ChevronDown, Facebook, Heart, Home, Instagram, Languages, LayoutDashboard, LayoutGrid, Linkedin,
  LogOut, Mail, MapPin, Menu, Moon, Phone, ShoppingCart, Store as StoreIcon, Sun, Tag, Twitter, User, X
} from 'lucide-vue-next';
import { useAuthStore } from '@/stores/auth';
import { useCartStore } from '@/stores/cart';
import { storefront } from '@/services/storefront';
import { useI18n } from '@/i18n';
import { useTheme, brand } from '@/theme';
import { catName } from '@/utils/i18nData';
import { catImage, onImgError } from '@/utils/media';
import CartFlyout from '@/components/CartFlyout.vue';
import SearchBox from '@/components/SearchBox.vue';

const route = useRoute();
const router = useRouter();
const auth = useAuthStore();
const cart = useCartStore();
const { t, locale, setLocale } = useI18n();
const { theme, toggleTheme } = useTheme();

// Contact details and social links come from Platform Settings; an unset one is
// simply not shown (never a made-up number or a dead "#" link).
const cfg = computed(() => brand.value || {});
const socials = computed(() =>
  [
    { icon: Facebook, url: cfg.value.facebook, name: 'Facebook' },
    { icon: Twitter, url: cfg.value.twitter, name: 'X' },
    { icon: Instagram, url: cfg.value.instagram, name: 'Instagram' },
    { icon: Linkedin, url: cfg.value.linkedin, name: 'LinkedIn' }
  ].filter((s) => s.url)
);

const categories = ref([]);
const catOpen = ref(false);
const accountOpen = ref(false);
const drawer = ref(false);
const megaRoot = ref(null);
const accountRoot = ref(null);

const topCats = computed(() =>
  [...categories.value].sort((a, b) => (b.product_count || 0) - (a.product_count || 0)).slice(0, 12)
);
const categoryLink = (c) => ({ name: 'products', query: { category: c.name } });
const dealsLink = { name: 'products', query: { on_sale: 1 } };
const nav = [
  { label: 'market.browseAll', to: { name: 'products' }, on: () => route.name === 'products' && !route.query.on_sale },
  { label: 'nav.stores', to: { name: 'stores' }, on: () => ['stores', 'store'].includes(route.name) },
  { label: 'nav.deals', to: dealsLink, on: () => route.name === 'products' && !!route.query.on_sale },
  { label: 'nav.support', to: { name: 'support' }, on: () => route.name === 'support' }
];
const tabs = [
  { label: 'nav.home', icon: Home, to: { name: 'home' }, on: () => route.name === 'home' },
  { label: 'nav.categories', icon: LayoutGrid, action: () => (drawer.value = true), on: () => drawer.value },
  { label: 'nav.stores', icon: StoreIcon, to: { name: 'stores' }, on: () => ['stores', 'store'].includes(route.name) },
  { label: 'market.cart', icon: ShoppingCart, action: () => cart.openDrawer(), badge: true, on: () => route.name === 'cart' },
  { label: 'nav.myAccount', icon: User, to: { name: 'account' }, on: () => route.name === 'account' }
];

const closeAll = () => {
  catOpen.value = false;
  accountOpen.value = false;
  drawer.value = false;
};
watch(() => route.fullPath, closeAll);
watch(drawer, (open) => (document.body.style.overflow = open ? 'hidden' : ''));

const onPointer = (e) => {
  if (!megaRoot.value?.contains(e.target)) catOpen.value = false;
  if (!accountRoot.value?.contains(e.target)) accountOpen.value = false;
};
const onKey = (e) => e.key === 'Escape' && closeAll();

const logout = async () => {
  await auth.logout();
  closeAll();
  router.push({ name: 'home' });
};

onMounted(async () => {
  document.addEventListener('pointerdown', onPointer);
  document.addEventListener('keydown', onKey);
  if (auth.isAuthenticated) cart.refreshCart();
  try {
    categories.value = (await storefront.categories()).data || [];
  } catch {
    categories.value = [];
  }
});
onBeforeUnmount(() => {
  document.removeEventListener('pointerdown', onPointer);
  document.removeEventListener('keydown', onKey);
  document.body.style.overflow = '';
});
</script>

<template>
  <div class="flex min-h-screen flex-col bg-white pb-16 text-ink lg:pb-0 dark:bg-[var(--d-page)]">
    <a href="#main" class="sr-only focus:not-sr-only focus:fixed focus:start-4 focus:top-4 focus:z-[200] focus:rounded-lg focus:bg-white focus:px-4 focus:py-2 focus:shadow-pop">{{ t('market.skipToContent') }}</a>

    <!-- Header: dark in both themes, so the logo always sits on the same colour -->
    <header class="sticky top-0 z-40 bg-coal text-white">
      <div class="container flex flex-wrap items-center gap-x-3 gap-y-2 py-2.5 lg:flex-nowrap lg:gap-6 lg:py-3">
        <button class="-ms-2 grid h-11 w-11 place-items-center rounded-lg hover:bg-white/10 lg:hidden" :aria-label="t('nav.menu')" @click="drawer = true"><Menu class="h-6 w-6" /></button>
        <RouterLink :to="{ name: 'home' }" class="shrink-0" aria-label="EMTECP"><img src="/brand/logo-dark.svg" alt="EMTECP" class="h-9 w-auto lg:h-11" /></RouterLink>
        <div class="order-last w-full lg:order-none lg:flex-1"><SearchBox :categories="topCats" /></div>

        <div class="ms-auto flex items-center lg:gap-1">
          <button class="header-item hidden lg:flex" @click="setLocale(locale === 'ar' ? 'en' : 'ar')"><Languages class="h-4 w-4" /> <b class="text-sm">{{ t('market.langSwitch') }}</b></button>
          <button class="header-item hidden lg:flex" :aria-label="theme === 'dark' ? t('market.lightMode') : t('market.darkMode')" :title="theme === 'dark' ? t('market.lightMode') : t('market.darkMode')" @click="toggleTheme"><component :is="theme === 'dark' ? Sun : Moon" class="h-5 w-5" /></button>
          <div ref="accountRoot" class="relative hidden lg:block">
            <button class="header-item text-start" :aria-expanded="accountOpen" @click="accountOpen = !accountOpen">
              <span><span class="block max-w-[9rem] truncate text-xs text-white/75">{{ auth.isAuthenticated ? t('market.hello', { name: auth.displayName }) : t('market.helloGuest') }}</span><b class="block text-sm leading-5">{{ t('market.accountOrders') }}</b></span>
              <ChevronDown class="h-4 w-4 self-end text-white/60" />
            </button>
            <div v-if="accountOpen" class="absolute end-0 top-full mt-1 w-56 overflow-hidden rounded-lg border border-slate-200 bg-white py-1.5 shadow-pop">
              <template v-if="auth.isAuthenticated">
                <RouterLink :to="{ name: 'account' }" class="dropdown-item"><User class="h-4 w-4" /> {{ t('nav.myAccount') }}</RouterLink>
                <RouterLink v-if="auth.isSeller" :to="{ name: 'admin-dashboard' }" class="dropdown-item"><LayoutDashboard class="h-4 w-4" /> {{ t('nav.dashboard') }}</RouterLink>
                <RouterLink v-else :to="{ name: 'open-store' }" class="dropdown-item"><StoreIcon class="h-4 w-4" /> {{ t('market.openStore') }}</RouterLink>
                <button class="dropdown-item w-full" @click="logout"><LogOut class="h-4 w-4" /> {{ t('nav.logout') }}</button>
              </template>
              <template v-else>
                <RouterLink :to="{ name: 'login' }" class="dropdown-item">{{ t('nav.login') }}</RouterLink>
                <RouterLink :to="{ name: 'register' }" class="dropdown-item">{{ t('nav.register') }}</RouterLink>
              </template>
            </div>
          </div>
          <RouterLink :to="{ name: 'account' }" class="header-item text-white" :aria-label="t('nav.wishlist')" :title="t('nav.wishlist')"><Heart class="h-6 w-6" /></RouterLink>
          <button class="header-item" :aria-label="`${t('nav.myCart')} (${cart.count})`" @click="cart.openDrawer()">
            <span class="relative"><ShoppingCart class="h-6 w-6" /><span v-if="cart.count" class="absolute -end-2 -top-2 grid h-5 min-w-5 place-items-center rounded-full bg-primary-600 px-1 text-[11px] font-bold text-white">{{ cart.count }}</span></span>
            <b class="hidden text-sm lg:inline">{{ t('market.cart') }}</b>
          </button>
        </div>
      </div>

      <!-- Desktop navigation -->
      <div ref="megaRoot" class="relative hidden bg-[#2E2E2E] lg:block">
        <div class="container flex h-10 items-center gap-1 text-sm">
          <button class="-ms-2 flex h-10 items-center gap-2 px-3 font-bold hover:bg-white/10" :aria-expanded="catOpen" @click="catOpen = !catOpen"><Menu class="h-5 w-5" /> {{ t('nav.allCategories') }}</button>
          <RouterLink v-for="item in nav" :key="item.label" :to="item.to" class="flex h-10 items-center whitespace-nowrap px-3 text-white hover:bg-white/10" :class="{ 'shadow-[inset_0_-3px_0] shadow-primary-600 font-bold': item.on() }">{{ t(item.label) }}</RouterLink>
          <div class="hidden min-w-0 flex-1 overflow-hidden xl:flex">
            <RouterLink v-for="c in topCats.slice(0, 5)" :key="c.name" :to="categoryLink(c)" class="flex h-10 items-center whitespace-nowrap px-3 text-white/80 hover:bg-white/10 hover:text-white">{{ catName(c) }}</RouterLink>
          </div>
          <RouterLink :to="{ name: 'open-store' }" class="ms-auto flex h-10 items-center gap-2 whitespace-nowrap px-3 font-bold text-accent hover:bg-white/10"><StoreIcon class="h-4 w-4" /> {{ t('market.openStore') }}</RouterLink>
        </div>
        <div v-if="catOpen" class="absolute inset-x-0 top-full border-t border-slate-200 bg-white text-ink shadow-pop">
          <div class="container py-6">
            <div class="grid grid-cols-4 gap-2 xl:grid-cols-6">
              <RouterLink v-for="c in topCats" :key="c.name" :to="categoryLink(c)" class="flex items-center gap-3 rounded-xl p-2 text-ink hover:bg-lightbg">
                <img :src="catImage(c, 112)" alt="" width="56" height="56" loading="lazy" class="h-14 w-14 shrink-0 rounded-xl object-cover" @error="onImgError" />
                <span class="min-w-0"><b class="block truncate text-sm font-semibold">{{ catName(c) }}</b><span class="text-xs text-muted">{{ t('market.products', { n: c.product_count }) }}</span></span>
              </RouterLink>
            </div>
            <p v-if="!topCats.length" class="text-sm text-muted">{{ t('market.emptyCategory') }}</p>
            <RouterLink :to="{ name: 'products' }" class="mt-4 inline-block text-sm font-semibold text-primary-600 hover:underline">{{ t('market.browseAll') }}</RouterLink>
          </div>
        </div>
      </div>
    </header>

    <main id="main" class="flex-1" :class="{ 'pb-14': route.name !== 'home' }">
      <RouterView v-slot="{ Component }">
        <Transition name="page" mode="out-in"><component :is="Component" /></Transition>
      </RouterView>
    </main>

    <!-- Footer -->
    <footer class="bg-coal text-white/70">
      <div class="container grid gap-10 py-14 sm:grid-cols-2 lg:grid-cols-[1.6fr_1fr_1fr_1.2fr]">
        <div>
          <img src="/brand/logo-dark.svg" alt="EMTECP" class="h-14 w-auto" loading="lazy" />
          <p class="mt-4 max-w-sm text-sm leading-7">{{ t('footer.about') }}</p>
          <div v-if="socials.length" class="mt-5 flex gap-2">
            <a v-for="s in socials" :key="s.name" :href="s.url" target="_blank" rel="noopener" :aria-label="s.name" class="grid h-10 w-10 place-items-center rounded-full border border-white/20 text-white hover:bg-white hover:text-coal"><component :is="s.icon" class="h-4 w-4" /></a>
          </div>
        </div>
        <nav :aria-label="t('market.footer.shop')">
          <h2 class="mb-4 text-base font-bold text-white">{{ t('market.footer.shop') }}</h2>
          <ul class="space-y-2.5 text-sm">
            <li><RouterLink :to="{ name: 'products' }" class="footer-link">{{ t('market.browseAll') }}</RouterLink></li>
            <li><RouterLink :to="{ name: 'stores' }" class="footer-link">{{ t('nav.stores') }}</RouterLink></li>
            <li><RouterLink :to="dealsLink" class="footer-link">{{ t('nav.deals') }}</RouterLink></li>
            <li><RouterLink :to="{ name: 'account' }" class="footer-link">{{ t('footer.orderHistory') }}</RouterLink></li>
          </ul>
        </nav>
        <nav :aria-label="t('market.footer.sell')">
          <h2 class="mb-4 text-base font-bold text-white">{{ t('market.footer.sell') }}</h2>
          <ul class="space-y-2.5 text-sm">
            <li><RouterLink :to="{ name: 'open-store' }" class="footer-link">{{ t('market.openStore') }}</RouterLink></li>
            <li><RouterLink :to="{ name: 'seller-login' }" class="footer-link">{{ t('market.footer.sellerLogin') }}</RouterLink></li>
          </ul>
        </nav>
        <div>
          <h2 class="mb-4 text-base font-bold text-white">{{ t('market.footer.help') }}</h2>
          <ul class="space-y-2.5 text-sm">
            <li><RouterLink :to="{ name: 'support' }" class="footer-link">{{ t('nav.help') }}</RouterLink></li>
            <li v-if="cfg.support_email"><a :href="`mailto:${cfg.support_email}`" class="footer-link inline-flex items-center gap-2"><Mail class="h-4 w-4" /> <span dir="ltr">{{ cfg.support_email }}</span></a></li>
            <li v-if="cfg.support_phone"><a :href="`tel:${cfg.support_phone}`" class="footer-link inline-flex items-center gap-2"><Phone class="h-4 w-4" /> <span dir="ltr">{{ cfg.support_phone }}</span></a></li>
            <li v-if="cfg.address" class="flex items-center gap-2"><MapPin class="h-4 w-4" /> {{ cfg.address }}</li>
          </ul>
        </div>
      </div>
      <div class="border-t border-white/10"><p class="container py-5 text-sm">{{ t('footer.rights') }}</p></div>
    </footer>

    <!-- Mobile tab bar -->
    <nav class="fixed inset-x-0 bottom-0 z-40 grid grid-cols-5 border-t border-slate-200 bg-white pb-[env(safe-area-inset-bottom)] lg:hidden" :aria-label="t('nav.menu')">
      <component
        :is="tab.to ? 'RouterLink' : 'button'"
        v-for="tab in tabs"
        :key="tab.label"
        :to="tab.to"
        class="relative flex h-16 flex-col items-center justify-center gap-1 text-[11px] font-semibold"
        :class="tab.on() ? 'text-primary-600' : 'text-muted'"
        @click="tab.action?.()"
      >
        <span class="relative">
          <component :is="tab.icon" class="h-5 w-5" />
          <span v-if="tab.badge && cart.count" class="absolute -end-2.5 -top-2 grid h-4 min-w-4 place-items-center rounded-full bg-primary-600 px-1 text-[10px] font-bold text-white">{{ cart.count }}</span>
        </span>
        {{ t(tab.label) }}
      </component>
    </nav>

    <!-- Mobile drawer -->
    <div v-if="drawer" class="fixed inset-0 z-50 lg:hidden" role="dialog" aria-modal="true" :aria-label="t('nav.menu')">
      <div class="absolute inset-0 bg-black/50" @click="drawer = false"></div>
      <div class="absolute inset-y-0 start-0 flex w-[86%] max-w-sm flex-col overflow-y-auto bg-white">
        <div class="flex items-center justify-between bg-coal p-4 text-white">
          <img src="/brand/logo-dark.svg" alt="EMTECP" class="h-9 w-auto" />
          <button class="grid h-10 w-10 place-items-center rounded-full hover:bg-white/10" :aria-label="t('common.close')" @click="drawer = false"><X class="h-5 w-5" /></button>
        </div>
        <div class="space-y-1 p-3">
          <RouterLink v-for="item in nav" :key="item.label" :to="item.to" class="block rounded-xl px-3 py-3 font-semibold text-ink hover:bg-lightbg">{{ t(item.label) }}</RouterLink>
          <RouterLink v-if="auth.isSeller" :to="{ name: 'admin-dashboard' }" class="flex items-center gap-2 rounded-xl px-3 py-3 font-semibold text-ink hover:bg-lightbg"><LayoutDashboard class="h-4 w-4" /> {{ t('nav.dashboard') }}</RouterLink>
          <RouterLink v-else :to="{ name: 'open-store' }" class="flex items-center gap-2 rounded-xl bg-primary-50 px-3 py-3 font-semibold text-primary-700"><StoreIcon class="h-4 w-4" /> {{ t('market.openStore') }}</RouterLink>
        </div>
        <div class="border-t border-slate-200 p-3">
          <h2 class="flex items-center gap-2 px-3 py-2 text-sm font-bold text-muted"><Tag class="h-4 w-4" /> {{ t('nav.categories') }}</h2>
          <RouterLink v-for="c in categories" :key="c.name" :to="categoryLink(c)" class="flex items-center gap-3 rounded-xl px-3 py-2 text-ink hover:bg-lightbg">
            <img :src="catImage(c, 80)" alt="" width="40" height="40" loading="lazy" class="h-10 w-10 rounded-lg object-cover" @error="onImgError" />
            <span class="flex-1 truncate text-sm font-medium">{{ catName(c) }}</span><span class="text-xs text-muted">{{ c.product_count }}</span>
          </RouterLink>
        </div>
        <div class="mt-auto flex gap-2 border-t border-slate-200 p-4">
          <button class="btn btn-outline flex-1" @click="setLocale(locale === 'ar' ? 'en' : 'ar')"><Languages class="h-4 w-4" /> {{ t('market.langSwitch') }}</button>
          <button class="btn btn-outline flex-1" @click="toggleTheme"><component :is="theme === 'dark' ? Sun : Moon" class="h-4 w-4" /> {{ theme === 'dark' ? t('market.lightMode') : t('market.darkMode') }}</button>
        </div>
      </div>
    </div>

    <CartFlyout />
  </div>
</template>

<style scoped>
.footer-link {
  color: rgb(255 255 255 / 0.7);
}
.footer-link:hover {
  color: #fff;
}
</style>
