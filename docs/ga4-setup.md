# Google Analytics 4 and the vault demonstration

The browser's required custom event is `upload_photo`. It is sent only after successful upload and explicit analytics consent, and contains only MIME type and a coarse size bucket. Microsoft account details, photo titles, original filenames and signed image URLs are excluded.

1. Sign in to Google Analytics using the intended project owner's Google account. Use an existing account or create one with the owner's acceptance of the service terms. Create a dedicated **Luma Gallery** GA4 property and a Web data stream for the actual AWS HTTPS frontend origin.
2. **Turn Enhanced measurement off on this stream.** This assignment uses the custom event and a sanitized page view. Automatic outbound-link tracking must not collect the private signed image/download URLs. Do not change an unrelated property's collection settings.
3. Record the public `G-...` measurement ID. Set GitHub's public repository variable `GA4_MEASUREMENT_ID`. For the recording, `GA4_DEBUG = true` also enables `debug_mode` on the custom upload event so it can be inspected in DebugView. It can be disabled after the demo. Neither value is a secret.
4. To demonstrate a real vault read, create a Measurement Protocol API secret for this stream and initialize the already Terraform-managed `ga4-api-secret` in Google Secret Manager. The account owner handles the secret value privately; never paste it into chat, a repository, `.tfvars`, a workflow variable, an environment variable or a recording. Terraform owns the secret container/IAM and deliberately does not own its payload/version.
5. After the vault version is enabled, the next main deployment passes the public measurement ID to the worker and frontend. The worker retrieves the secret version at runtime and sends the optional aggregate `thumbnail_generated` event with a new random client ID unrelated to a user. A failed analytics request does not fail thumbnail generation, and logs omit secret-bearing URLs.
6. Refresh the gallery, choose **Allow analytics**, upload a generated test image and verify `upload_photo` in GA4 Realtime or DebugView. HTTP success from the Measurement Protocol endpoint alone does not prove event acceptance. Record the actual visible event before marking this requirement complete.

The tag is not loaded inside a popup or on an OAuth callback carrying codes/tokens. Page locations exclude all queries/fragments and referrers contain only their origin. The Node tests cover these privacy boundaries.

## Verified deployment

On 2026-12-13 the dedicated property `569523190` / web stream `16540277532` was deployed using public measurement ID `G-5CQ5Y7751V`. The owner initialized enabled Secret Manager version 1 privately. After the successful merge deployment, a signed-in browser upload with analytics consent produced both `upload_photo = 1` and `thumbnail_generated = 1` in Realtime. [The actual screenshot](evidence/ga4-realtime.jpg) records this result. The generated **Analytics demo** photo remains in the gallery for recording. `GA4_DEBUG=true` enables demonstration inspection; disable it after the recording.

Document the actual property/stream setup and owner-managed secret payload initialization as manual bootstrap exceptions after performing them. The existing GCP Terraform remains responsible for the private secret container, IAM and runtime configuration. Do not mark analytics complete until the frontend event is actually observed.

References: [GA4 setup](https://support.google.com/analytics/answer/14183469), [Google tag configuration](https://developers.google.com/analytics/devguides/collection/ga4/reference/config), [Measurement Protocol](https://developers.google.com/analytics/devguides/collection/protocol/ga4/sending-events).
