import assert from 'node:assert/strict';
import test from 'node:test';
import { safeAnalyticsContext } from '../src/analytics-context.js';

test('the Microsoft callback popup never initializes analytics', () => {
  assert.equal(safeAnalyticsContext({ href: 'https://gallery.example/', hasOpener: true }), null);
});

test('OAuth codes or tokens in a query prevent analytics', () => {
  assert.equal(safeAnalyticsContext({ href: 'https://gallery.example/?code=sample-code&state=sample' }), null);
  assert.equal(safeAnalyticsContext({ href: 'https://gallery.example/?access_token=sample-token' }), null);
});

test('OAuth fragments prevent analytics even without an opener', () => {
  assert.equal(safeAnalyticsContext({ href: 'https://gallery.example/#code=sample-code&state=sample' }), null);
  assert.equal(safeAnalyticsContext({ href: 'https://gallery.example/#id_token=sample-token' }), null);
});

test('regular page parameters and signed-link referrer details are stripped', () => {
  assert.deepEqual(safeAnalyticsContext({ href: 'https://gallery.example/?search=private-title#private-fragment',
    referrer: 'https://storage.googleapis.com/private-bucket/photo?X-Goog-Signature=sample-signature' }), {
    page_location: 'https://gallery.example/', page_referrer: 'https://storage.googleapis.com',
  });
});

test('malformed and non-web locations do not produce analytics context', () => {
  assert.equal(safeAnalyticsContext({ href: 'not a URL' }), null);
  assert.equal(safeAnalyticsContext({ href: 'file:///private/local/path' }), null);
});

test('a malformed referrer is omitted without disrupting an ordinary page', () => {
  assert.deepEqual(safeAnalyticsContext({ href: 'https://gallery.example/', referrer: 'not a URL' }), {
    page_location: 'https://gallery.example/', page_referrer: '',
  });
});
