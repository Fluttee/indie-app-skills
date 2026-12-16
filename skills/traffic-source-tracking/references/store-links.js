// Store links that name the link which brought the visitor, so an install can
// be traced to it: in Google Play's referrer, and in the App Store's campaign.
// The link's UTM values are kept for this browser session (they name a post,
// never a person), so a store button still has them after a few pages.
// Sources that start with web_ are this site's own (web_home, web_qr): they
// never replace the link the visitor came from. With no UTM values the links
// stay plain, but on the home page they count as web_home.
// Loaded before get-app.js and site.js, which use window.storeLinks.
'use strict';

(function () {
  var KEY = 'utm';
  // The same links as the buttons in index.html and app.html.
  var PLAY = 'https://play.google.com/store/apps/details?id=com.example.app';
  var APP_STORE = 'https://apps.apple.com/app/id0000000000';
  // The number after pt= in a campaign link made in App Store Connect (the
  // app, Analytics, Acquisition, Campaigns). One per Apple developer account:
  // change it when the app moves. While it is empty, App Analytics reports no
  // campaign.
  var APPLE_PROVIDER_TOKEN = '';
  // Apple's limit for the campaign (ct).
  var CAMPAIGN_MAX = 30;
  var FIELDS = {
    utm_source: /^[a-z0-9_.-]{1,32}$/,
    utm_medium: /^[a-z0-9_.-]{1,40}$/,
    utm_campaign: /^[a-z0-9_.-]{1,40}$/,
    utm_content: /^[a-z0-9_.-]{1,40}$/,
  };
  var NAMES = Object.keys(FIELDS);

  var query = new URLSearchParams(location.search);
  var given = {};
  NAMES.forEach(function (name) {
    given[name] = query.get(name);
  });
  var own = valid(given);
  var visit = own && own.utm_source.indexOf('web_') !== 0 ? own : null;
  try {
    if (visit) sessionStorage.setItem(KEY, JSON.stringify(visit));
    else visit = valid(JSON.parse(sessionStorage.getItem(KEY)));
  } catch (error) {
    // Storage can be blocked; the values then count on this page only.
  }
  var home = location.pathname === '/' ? { utm_source: 'web_home' } : null;
  var utm = visit || own || home;

  window.storeLinks = { android: android, ios: ios, pageUrl: pageUrl };

  /**
   * The valid values, in lower case so TikTok and tiktok are one source. One
   * with any other character is left out; null with no source.
   */
  function valid(values) {
    var kept = {};
    NAMES.forEach(function (name) {
      var value = String((values && values[name]) || '').toLowerCase();
      if (FIELDS[name].test(value)) kept[name] = value;
    });
    return kept.utm_source ? kept : null;
  }

  function android() {
    if (!utm) return PLAY;
    return PLAY + '&referrer=' + encodeURIComponent(new URLSearchParams(utm).toString());
  }

  function ios() {
    if (!utm) return APP_STORE;
    var campaign = [utm.utm_source, utm.utm_content].filter(Boolean).join('-');
    var params = new URLSearchParams({ ct: campaign.slice(0, CAMPAIGN_MAX), mt: '8' });
    if (APPLE_PROVIDER_TOKEN) params.set('pt', APPLE_PROVIDER_TOKEN);
    return APP_STORE + '?' + params.toString();
  }

  /** This page's address with the visit's values, to open in another browser. */
  function pageUrl() {
    var url = new URL(location.href);
    NAMES.forEach(function (name) {
      url.searchParams.delete(name);
      if (utm && utm[name]) url.searchParams.set(name, utm[name]);
    });
    return url;
  }
})();
