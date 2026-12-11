# Security and operational notes

- Cloud mode is the backend default and fails startup when required identifiers are missing. Only explicit `APP_ENV=local` allows the one-user demo bypass and local file routes. Local development binds to loopback.
- The frontend only permits its local authentication shortcut when Vite is running in development mode. A production build never silently falls back to local sign-in.
- Entra validation permits RS256 only and verifies signature, issuer, API audience, expiry, activation time, tenant, SPA client and the delegated scope. The server derives ownership from signed `tid` and `oid` claims, never from browser-supplied owner fields.
- The API returns 404 for another user's photo. Database/storage keys and owner identifiers are excluded from API responses.
- Bearer tokens stay in MSAL session storage. No access token is placed in a URL. Cloud Storage links are bearer capabilities and must not be shared or logged.
- Only exact trusted frontend origins should be allowed by API and Storage CORS. CORS is not an authorization mechanism.
- Cloud Run must run in cloud mode. Its public invoker setting permits browsers to reach FastAPI; Entra still protects all photo routes. The function must require its Eventarc service identity, with no public invoker binding.
- JPEG/PNG/WebP files are decoded before publishing previews. Thumbnails remove embedded metadata and honor EXIF orientation; transparent images are composited on white. Originals preserve source metadata, so do not upload sensitive photographs for the assignment.
- Originals and thumbnails need different buckets. Only original object-finalized events trigger processing. Generation-pinned downloads, signed create-only uploads and a transactional final status update handle event replay, overwrite attempts and deletion races.
- Invalid images are marked failed and removed. Transient Google API errors propagate to Eventarc for retry. A real deployment still needs retry monitoring, a cleanup policy and an alert for photos stuck pending.
- Deletion leaves a tombstone so a late upload event cannot resurrect a record. Tombstones need a retention/cleanup policy in the cloud milestone. Existing signed URLs can remain usable until expiry unless their underlying object has been deleted.
- The local background task is a development simulation and does not survive a process crash. Cloud Eventarc delivers the real event in the deployed architecture.
- Listings are capped and the UI polls only while visible. The 100-photo application check is best effort under concurrent requests; it is not a rate limiter. A classroom deployment should limit instances and restrict the Entra tenant; a public production app needs stronger quotas and abuse controls.
- `.env`, local data, Terraform states/plans, credentials JSON and build directories are ignored. No cloud keys are required. GitHub OIDC and runtime service identities will provide cloud access.
- Terraform secrets can enter state even if marked `sensitive`. Use an encrypted private remote backend and keep GA4 secret payload initialization outside Terraform. Never save a secret into `.tfvars` or a frontend `VITE_` variable.
- Frontend analytics is opt-in. The `upload_photo` event includes MIME type and a coarse size bucket only. The optional worker event uses a random, per-event client ID; do not correlate it with account IDs or gallery records. Its API secret is retrieved through Secret Manager; failed delivery logs never print URLs containing that secret.
- Browser visual checks and unit tests do not prove cloud IAM, sign-in consent, billing, GA4 receipt or event delivery. Those checks require the actual deployed environment.
