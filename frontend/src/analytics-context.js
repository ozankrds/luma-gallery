const authParameters = ['code', 'id_token', 'access_token', 'client_info', 'session_state', 'error_description'];

// Analytics must not run inside the Microsoft callback popup or collect callback parameters.
export function safeAnalyticsContext({ href, referrer = '', hasOpener = false }) {
  if (hasOpener) return null;
  try {
    const page = new URL(href);
    if (!['https:', 'http:'].includes(page.protocol)) return null;
    const fragment = new URLSearchParams(page.hash.slice(1));
    if (authParameters.some((key) => page.searchParams.has(key) || fragment.has(key))) return null;
    let referralOrigin = '';
    if (referrer) {
      try {
        const referral = new URL(referrer);
        if (['https:', 'http:'].includes(referral.protocol)) referralOrigin = referral.origin;
      } catch { /* An absent or malformed referrer needs no reporting. */ }
    }
    return { page_location: page.origin + page.pathname, page_referrer: referralOrigin };
  } catch {
    return null;
  }
}
