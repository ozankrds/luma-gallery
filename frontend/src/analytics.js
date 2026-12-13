import { safeAnalyticsContext } from './analytics-context';

const measurementId = import.meta.env.VITE_GA4_MEASUREMENT_ID;
let enabled = false;

export function enableAnalytics() {
  if (!measurementId || enabled) return;
  const context = safeAnalyticsContext({
    href: window.location.href, referrer: document.referrer, hasOpener: Boolean(window.opener),
  });
  if (!context) return;
  enabled = true;
  window.dataLayer = window.dataLayer || [];
  window.gtag = function () { window.dataLayer.push(arguments); };
  window.gtag('js', new Date());
  window.gtag('config', measurementId, { send_page_view: true, allow_google_signals: false, ...context });
  const script = document.createElement('script');
  script.async = true;
  script.src = `https://www.googletagmanager.com/gtag/js?id=${encodeURIComponent(measurementId)}`;
  document.head.appendChild(script);
}

export function trackUpload(file) {
  if (!enabled) return;
  window.gtag('event', 'upload_photo', {
    file_type: file.type,
    size_bucket: file.size < 1024 * 1024 ? 'under_1mb' : '1_to_5mb',
    ...(import.meta.env.VITE_GA4_DEBUG === 'true' ? { debug_mode: true } : {}),
  });
}

export const analyticsAvailable = Boolean(measurementId);
