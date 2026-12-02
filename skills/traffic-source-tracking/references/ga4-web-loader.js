// GA4 loader for a marketing site whose app reports to a separate Firebase
// GA4 property. Load it on every page right after the theme script:
//   <script src="/analytics.js" async></script>
// Replace LIVE_HOST and MEASUREMENT_ID. Used in production since 2026-12-03:
// the page view reached Realtime on the first deploy.
(() => {
  // Not on localhost, preview hosts or a copy of the site.
  if (window.location.hostname !== 'LIVE_HOST') return;
  // Not on pages the app opens in its in-app browser. An earlier synchronous
  // script sets this attribute when the URL carries the app's flag (for
  // example ?from=app); drop this line if the app adds no flag.
  if ('fromApp' in document.documentElement.dataset) return;

  const id = 'MEASUREMENT_ID'; // G-XXXXXXXXXX of the web stream
  window.dataLayer = window.dataLayer || [];
  window.gtag = function gtag() {
    // The Google tag reads the arguments object, not an array.
    window.dataLayer.push(arguments);
  };
  window.gtag('js', new Date());
  window.gtag('config', id);

  const tag = document.createElement('script');
  tag.async = true;
  tag.src = `https://www.googletagmanager.com/gtag/js?id=${id}`;
  document.head.appendChild(tag);
})();
