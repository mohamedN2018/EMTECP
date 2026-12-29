// Per-page title, description, social tags and structured data.
const BRAND = 'إم تيك بي | EMTECP';
const DEFAULT_IMAGE = '/brand/og-image.png';

const tag = (attr, key, value) => {
  let el = document.head.querySelector(`meta[${attr}="${key}"]`);
  if (!el) {
    el = document.createElement('meta');
    el.setAttribute(attr, key);
    document.head.appendChild(el);
  }
  el.setAttribute('content', value);
};

const absolute = (url) => new URL(url, window.location.origin).href;
const fallback = document.head.querySelector('meta[name="description"]')?.getAttribute('content') || '';

export function setSeo({ title = '', description = '', image = '', type = 'website', jsonLd = null, noindex = false } = {}) {
  const full = title ? `${title} · ${BRAND}` : BRAND;
  const text = (description || fallback).replace(/\s+/g, ' ').trim().slice(0, 160);
  const url = window.location.origin + window.location.pathname;
  document.title = full;
  tag('name', 'description', text);
  tag('name', 'robots', noindex ? 'noindex' : 'index,follow');
  tag('property', 'og:title', full);
  tag('property', 'og:description', text);
  tag('property', 'og:type', type);
  tag('property', 'og:url', url);
  tag('property', 'og:image', absolute(image || DEFAULT_IMAGE));

  let link = document.head.querySelector('link[rel="canonical"]');
  if (!link) {
    link = document.createElement('link');
    link.rel = 'canonical';
    document.head.appendChild(link);
  }
  link.href = url;

  document.getElementById('json-ld')?.remove();
  if (jsonLd) {
    const script = document.createElement('script');
    script.id = 'json-ld';
    script.type = 'application/ld+json';
    script.textContent = JSON.stringify(jsonLd);
    document.head.appendChild(script);
  }
}
