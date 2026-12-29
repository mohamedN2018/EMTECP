import { t } from '@/i18n';

// Product/store imagery. Only REAL uploaded images are shown; when there is
// none we render a clean, neutral local placeholder (no external/stock photos),
// so what you see is always the seller's own image.

// A neutral "no image yet" placeholder (inline SVG — no network request).
const neutralSvg = (w, h) =>
  'data:image/svg+xml;utf8,' +
  encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">` +
      `<rect width="${w}" height="${h}" fill="#ececec"/>` +
      `<g transform="translate(${w / 2} ${h / 2})" fill="#c9c9c9">` +
      `<circle cx="${-w * 0.09}" cy="${-h * 0.07}" r="${Math.max(6, h * 0.06)}"/>` +
      `<path d="M${-w * 0.2} ${h * 0.16} L${-w * 0.05} ${-h * 0.05} L${w * 0.03} ${h * 0.09} L${w * 0.12} ${-h * 0.02} L${w * 0.2} ${h * 0.16} Z"/>` +
      `</g></svg>`
  );

// Reads a brand CSS variable (an RGB triplet like "242 139 0") as a CSS colour,
// so generated imagery follows the platform's LIVE theme (recolours on save).
const brandColor = (name, fallback) => {
  try {
    const v = getComputedStyle(document.documentElement).getPropertyValue(name).trim();
    if (!v) return fallback;
    return /^\d/.test(v) ? `rgb(${v.replace(/\s+/g, ',')})` : v;
  } catch {
    return fallback;
  }
};

// Branded "no image yet" product placeholder that re-colours with the theme's
// primary colour (and adapts to dark mode). Inline SVG — same-origin, no network.
export const productPlaceholder = (w = 400, h = 300) => {
  const dark = document.documentElement.classList.contains('dark');
  const c = brandColor(dark ? '--c-primary-400' : '--c-primary-600', '#E60000');
  const bg = dark ? '#202224' : '#f4f4f4';
  const bagFill = dark ? 'none' : brandColor('--c-primary-50', '#FFEBEB');
  const sub = dark ? '#a3a3a3' : '#8a8a8a';
  const svg =
    `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" role="img" aria-label="EMTECP">` +
    `<rect width="${w}" height="${h}" fill="${bg}"/>` +
    `<g transform="translate(${w / 2} ${h * 0.43})" fill="none" stroke="${c}" stroke-width="9" stroke-linejoin="round" stroke-linecap="round">` +
    `<path d="M-52 -18 h104 a6 6 0 0 1 6 6.6 l-9 74 a14 14 0 0 1 -14 12.4 h-76 a14 14 0 0 1 -14 -12.4 l-9 -74 a6 6 0 0 1 6 -6.6 Z" fill="${bagFill}"/>` +
    `<path d="M-27 -18 v-9 a27 27 0 0 1 54 0 v9"/>` +
    `</g>` +
    `<text x="${w / 2}" y="${h * 0.8}" text-anchor="middle" font-family="Cairo, 'Segoe UI', Arial, sans-serif" font-size="24" font-weight="700" fill="${c}">EMTECP</text>` +
    `<text x="${w / 2}" y="${h * 0.88}" text-anchor="middle" font-family="Cairo, 'Segoe UI', Arial, sans-serif" font-size="14" fill="${sub}">لا توجد صورة</text>` +
    `</svg>`;
  return 'data:image/svg+xml;utf8,' + encodeURIComponent(svg);
};

// First real image from a product: the cover (`image`) or the first gallery item.
const realProductImage = (p) => p?.image || p?.images?.[0]?.image || p?.images?.[0] || '';

export const productImage = (p) => realProductImage(p) || productPlaceholder();

// A category shows its uploaded picture, else a plain tile with its initial.
const initialTile = (label, w, h) => {
  const text = escapeXml(label ? Array.from(label)[0].toUpperCase() : 'E');
  return (
    'data:image/svg+xml;utf8,' +
    encodeURIComponent(
      `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}">` +
        `<rect width="${w}" height="${h}" fill="#e9e9e9"/>` +
        `<text x="50%" y="52%" text-anchor="middle" dominant-baseline="central" ` +
        `font-family="Cairo, 'Segoe UI', Arial, sans-serif" font-size="${Math.min(w, h) * 0.42}" ` +
        `font-weight="800" fill="#8a8a8a">${text}</text></svg>`
    )
  );
};
const escapeXml = (s) =>
  s.replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' })[c]);

export const catImage = (cat, s = 400) => cat?.image || initialTile(String(cat?.name || '').trim(), s, s);

export const storeBanner = (store, w = 1200, h = 320) => store?.banner || neutralSvg(w, h);

export const storeLogo = (store, size = 96) =>
  store?.logo || initialTile(String(store?.name || '').trim(), size, size);

export const onImgError = (e) => {
  const el = e.target;
  if (el.dataset.fb) return;
  el.dataset.fb = '1';
  el.src = productPlaceholder();
};

const plain = new Intl.NumberFormat('en-US', { maximumFractionDigits: 0 });
const cents = new Intl.NumberFormat('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });

// "32500.00", "EGP" -> "32,500 ج.م" (piastres only when there are any).
export const money = (value, currency = '') => {
  if (value == null || value === '') return '—';
  const n = Number(value);
  if (!Number.isFinite(n)) return String(value);
  const label = currency === 'EGP' ? t('market.currencyEGP') : currency;
  return `${(Number.isInteger(n) ? plain : cents).format(n)} ${label}`.trim();
};

// Whole-number discount for a "Save 15%" badge; 0 when the item is not on sale.
export const discountPercent = (price, was) => {
  const now = Number(price);
  const before = Number(was);
  return before > now && now >= 0 ? Math.round((1 - now / before) * 100) : 0;
};
