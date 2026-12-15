# Luma Gallery

A private photo gallery built for an AWS + Google Cloud architecture assignment. Users upload photographs, browse generated thumbnails, rename photos and delete them. Photo records belong to the signed-in user.

**Deployment retired on 2026-12-15 after recording the demo.** The Microsoft sign-in, private uploads/thumbnails, Firestore persistence, token validation, GA4 events, Terraform and OIDC deployment flow were verified before teardown. AWS and Google Cloud application resources have now been removed, and the dedicated Google project has billing disabled and deletion requested. The repository, cost screenshots and [demo video](https://youtu.be/T3ak7kz6h08) remain available for assessment.

Former deployment endpoints (now offline): [AWS frontend](https://xt2vqbmc46y255bgyblmasez7m0nssde.lambda-url.eu-central-1.on.aws/) and [Google API health](https://luma-api-th5iicvf7a-uc.a.run.app/health). Use the demo video to see the running environment, or follow the setup guide to recreate it. The deployed API required valid Entra tokens for all photo routes and provided no development bypass.

## Run locally on Windows

Prerequisites: Python 3.13, Node.js 22.12+ (or a newer supported LTS), npm, Git.

From the repository root:

```powershell
python -m venv .venv
./.venv/Scripts/python.exe -m pip install -r backend/requirements-dev.txt -r worker/requirements.txt
npm.cmd --prefix frontend ci
```

Open two terminals in the repository root:

```powershell
# Terminal 1
./scripts/dev-api.ps1
```

```powershell
# Terminal 2
./scripts/dev-web.ps1
```

Visit **http://localhost:5173**. The local API documentation is at http://127.0.0.1:8000/docs.

If PowerShell blocks scripts, run the underlying commands in your terminal:

```powershell
# Terminal 1
$env:APP_ENV = 'local'
$env:LOCAL_DATA_DIR = Join-Path (Get-Location) '.local'
./.venv/Scripts/python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload --reload-dir backend --reload-dir worker
```

```powershell
# Terminal 2
npm.cmd --prefix frontend run dev
```

Linux/macOS equivalent:

```bash
python3.13 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements-dev.txt -r worker/requirements.txt
npm --prefix frontend ci
APP_ENV=local LOCAL_DATA_DIR=.local .venv/bin/python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
# In a second terminal:
npm --prefix frontend run dev
```

Local mode uses one demonstration user, SQLite in `.local/gallery.db`, files in `.local/files`, and an in-process background task. Restarting the server preserves photos. **Local mode does not demonstrate Entra authentication, a cloud database, or a real event trigger.** The cloud configuration enables those separately. Do not expose local mode to the Internet.

## Architecture

```mermaid
flowchart LR
    User[Browser]
    subgraph AWS
      Web[Lambda HTTPS URL · React frontend]
      Site[(Private S3 frontend bucket)]
      Web -->|Execution role · private read| Site
    end
    Entra[Microsoft Entra ID · required sign-in provider]
    subgraph Google Cloud
      API[Cloud Run · FastAPI]
      DB[(Firestore · photo records)]
      Originals[(Private originals bucket)]
      Events[Eventarc · object finalized]
      Worker[Cloud Run function · Pillow]
      Thumbs[(Private thumbnails bucket)]
      Secrets[Secret Manager · GA4 API secret]
    end
    GA[Google Analytics 4]
    User --> Web
    Web -->|Sign in · authorization code + PKCE| Entra
    Web -->|Entra access token| API
    API -->|Validate JWT signature, issuer, audience and scope| Entra
    API --> DB
    API -->|Issue signed upload and read URLs| Web
    Web -->|Signed upload| Originals
    Originals --> Events --> Worker
    Worker --> Originals
    Worker --> Thumbs
    Worker --> DB
    Worker --> Secrets
    Worker -.->|Optional aggregate processing event| GA
    Web -->|Consented upload_photo event| GA
```

The AWS-hosted interface calls the Google Cloud API and uploads to its private storage. AWS supplies an HTTPS Lambda frontend backed by private S3; Google Cloud supplies the API, data and event processing services. CloudFront creation was rejected because the new AWS account is awaiting verification; Terraform retains an optional CloudFront path for later. Microsoft Entra ID remains the identity provider because the assignment explicitly requires it. No application hosting, storage or deployment resources run on Azure.

## Project structure

```text
frontend/                  React/Vite interface, MSAL sign-in and GA4
backend/app/               FastAPI, Entra JWT validation, SQLite/Firestore adapters
backend/tests/             Upload, persistence, authorization and event-handler tests
backend/Dockerfile         API container (build from the repository root)
worker/                    Storage-event Cloud Run function and shared image processing
infra/bootstrap/aws/       First AWS budget stack; temporary bootstrap state then remote migration
hosting/                   AWS Lambda static-file handler and tests
infra/aws/                 Private S3, HTTPS Lambda hosting and optional CloudFront
infra/gcp/                 Google application foundation and upload-event function
infra/gcp/api/             Cloud Run API, deployed after Entra and image configuration
infra/identity/            Required Entra API/SPA registrations (Microsoft Graph)
.github/workflows/         Application checks; cloud plan/deploy workflows still pending
scripts/                   Local development commands and temporary AWS CLI login
docs/                      Cloud setup sequence, security decisions and demo checklist
```

## Features and limits

- Upload JPEG, PNG and WebP images, up to **5 MiB** and **24 megapixels**.
- Preview status changes from pending to ready, or displays a failure.
- Generated previews are JPEG, at most 960 × 960, with embedded metadata removed. Originals retain their original metadata.
- Search, sort, rename, open the original and delete photos.
- A gallery is intended for at most 100 active photos per user. The limit is a best-effort application check, not a concurrency-safe billing quota.
- Cloud API authorization uses tenant-specific Entra **v2 access tokens**, delegated `Photos.ReadWrite`, and the approved SPA client. ID tokens are rejected by audience/scope checks.
- Signed image links expire after ten minutes. Anyone holding a valid signed URL can use it until it expires; never publish these links.
- GA4 loads only after the visitor permits analytics. `upload_photo` includes file type and a size category, without photo titles, filenames, account identifiers or image data.
- Analytics skips login popups and OAuth callbacks, strips page queries/fragments and reduces referrers to their origin. The dedicated GA4 stream must have Enhanced measurement off to avoid automatic signed-link collection; see [GA4 setup](docs/ga4-setup.md).

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Public process health and runtime mode |
| GET | `/api/photos` | Current user's gallery and temporary image links |
| POST | `/api/photos` | Reserve a record and obtain an upload URL |
| PATCH | `/api/photos/{id}` | Rename an owned photo |
| DELETE | `/api/photos/{id}` | Tombstone the record and remove its files |

Local-only `/api/local/uploads/{id}` and `/api/local/files/{id}` replace signed Cloud Storage requests. These routes are not registered in cloud mode. All gallery routes in cloud mode require a bearer access token. Cloud Run's endpoint must be reachable by browsers; application-level Entra validation protects the API. The event function remains private to its Eventarc identity.

## Checks

```powershell
./.venv/Scripts/python.exe -m pytest -q
./.venv/Scripts/python.exe -m ruff check backend worker hosting scripts/cloud-ci.py
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
```

GitHub Actions runs 37 Python application/deployment tests, six frontend privacy tests, the frontend build and static validation of seven Terraform roots. The [cloud workflow](.github/workflows/cloud.yml) calls those checks before authenticated application plans on trusted PRs and deployment on `main`, using separate OIDC identities on both providers. Cloud jobs are enabled after the [federation bootstrap](infra/bootstrap/federation/README.md). A production frontend build requires Entra/API configuration and disables sign-in if these are absent. A successful compile is not evidence of a working signed-in cloud application.

## Cloud setup and deployment

Follow [the cloud setup sequence](docs/cloud-setup.md). The first step is account access and **USD 5 budget alerts on AWS and Google Cloud**, before application infrastructure. Infrastructure will be created with Terraform, including Entra registrations where permissions allow it. Bootstrap state is migrated to a remote backend before regular plans and deployments.

Start with the [AWS budget bootstrap](infra/bootstrap/aws/README.md). AWS CLI and Terraform must be installed; `scripts/connect-aws.ps1` opens a browser login as `luma-bootstrap` and configures temporary credentials for Terraform. Review a saved budget plan before applying. No cloud hosting is created by that stack.

Container build, after Docker is installed:

```powershell
docker build -f backend/Dockerfile -t luma-gallery-api .
```

Do not run `gcloud run deploy`, create storage buckets in the console, or manually create app resources as an alternative to Terraform. Those commands would create infrastructure outside the required IaC workflow.

## Cost estimate and actual costs

Planning allowance: **USD 0–5 for a short, low-traffic classroom demo**, subject to region, credits, free-tier eligibility and actual usage. This is a target, not a measured bill or guarantee. Budget alerts and small private state storage are active; the actual console screenshots below record the reported costs at capture time.

| Item | Planned cost control |
|---|---|
| Lambda HTTPS + S3 | 128 MiB function, five-second timeout, private build files, seven-day logs; no paid domain or always-on server |
| Cloud Run API/function | Minimum instances 0; small instance sizes; maximum instances 2 |
| Firestore | Small Standard database; one free-quota eligible database; bounded gallery size |
| Cloud Storage | Small images; separate private buckets; build-source expiry; no public ACLs; destroy photo buckets after demo |
| Eventarc/Pub/Sub | Low event volume; source bucket only |
| Cloud Build/Artifact Registry | Infrequent builds; clean up old images and function sources |
| Secrets/remote state/logging | Few secret versions; minimal state operations; review retained logs |

Free compute does not mean free storage, network transfer or builds. [Lambda pricing](https://aws.amazon.com/lambda/pricing/), [S3 pricing](https://aws.amazon.com/s3/pricing/), [Cloud Run pricing](https://cloud.google.com/run/pricing), [Firestore pricing](https://cloud.google.com/firestore/pricing), [Storage pricing](https://cloud.google.com/storage/pricing), and [Eventarc pricing](https://cloud.google.com/eventarc/pricing) are the sources to use when selecting regions. AWS account age and offer eligibility affect available credits; do not assume the existing account has a new-account offer.

**Actual costs observed on 2026-12-13:** the Google Cloud Billing report, filtered to project number `414491166573` only, displayed **TRY 0.00 net cost** for December 1–13, including TRY 0.01 of savings. Reported Cloud Run usage was TRY 0.01 before those savings. AWS Bills displayed **USD 0.00 estimated grand total** for December 1–31, refreshed at 16:45 GMT+3, with **no detailed usage data available yet**. AWS also identified the account as using its free plan, with costs covered by credits. The owner used root sign-in only to read this bill because IAM billing access was disabled; no permissions or plan were changed.

These are delayed billing reports rounded to the displayed precision, not a guarantee that all recent usage is posted or that future usage is free. Refresh both providers' reports for the recording. Budget alerts notify; they are not an immediate spending cap. Destroy the app stacks after recording, then deliberately clean up bootstrap storage and retained artifacts once no state is needed.

![Actual AWS Bills page showing its estimated total and missing usage details](docs/evidence/aws-costs.jpg)

![Actual Google Cloud Billing report filtered to Luma Gallery](docs/evidence/gcp-costs.jpg)

## Manual resources and bootstrap exceptions

The `luma-gallery-monthly` AWS budget was created with Terraform on 2026-12-12: USD 5 per month, actual-cost notifications above 80% and 100%, and a forecast notification above 100%. AWS API reads confirmed the amount, thresholds and chosen email recipient. It covers the whole account and excludes credits/refunds from its underlying cost measure.

The dedicated Google project `luma-gallery-ozankrds-2026`, its project-scoped TRY 100 budget, selected email notification channel and private versioned state bucket were also created with Terraform. Google billing uses TRY, so the warning level is deliberately conservative. The initial ADC quota warning was resolved by selecting this project. Both bootstrap states were migrated to GCS and verified with no-change plans. No alert email address, credentials, state or plan files are committed.

Application state uses separate `luma/application/aws` and `luma/application/gcp` prefixes; federation state uses `luma/bootstrap/federation`. AWS hosting was verified with HTTPS 200 and unsigned S3 access denied (403). On 2026-12-12 a generated 1400 × 1000 PNG uploaded to private Google storage triggered the deployed function, produced a 960 × 686 JPEG without EXIF and changed its Firestore record to `ready`. Both photo buckets rejected unsigned reads. The generated objects and record were cleaned up afterward. This verifies storage/event/database behavior, not Entra authentication or the browser upload flow.

Pipeline evidence: [PR #1](https://github.com/ozankrds/luma-gallery/pull/1), its [successful OIDC Terraform plans](https://github.com/ozankrds/luma-gallery/actions/runs/49025463104), and the [successful deployment triggered by its merge](https://github.com/ozankrds/luma-gallery/actions/runs/49025702641). The jobs authenticated to both clouds without stored cloud keys. The API stage was explicitly deferred because Entra IDs are not configured; repeat the complete flow after Entra and GA4 setup. The production API container has also built successfully in Cloud Build and is stored by immutable digest in the private registry.

The Entra bootstrap was completed on 2026-12-13 using the existing university directory's permitted member app-registration policy. Terraform created only the two Luma registrations, their service principals and API identifier URI; optional administrator pre-authorization stayed disabled. A post-apply plan reported no changes, and Graph reads verified the v2 API scope and exact SPA callbacks. [PR #2](https://github.com/ozankrds/luma-gallery/pull/2) passed its [checks and OIDC plans](https://github.com/ozankrds/luma-gallery/actions/runs/49110311829). Its [successful main deployment](https://github.com/ozankrds/luma-gallery/actions/runs/49110521743) built the immutable API image, applied both API runtime resources and rebuilt the frontend with the real identifiers. Live checks confirmed cloud-mode health 200, missing-token 401, invalid-token 401, forged-signature 401, trusted-origin CORS and rejection of another origin.

The account owner then completed Microsoft sign-in in the live browser. A generated 12 KB PNG was uploaded through the authenticated AWS interface as **First light**. The private GCS upload triggered the real worker and the browser loaded its 960 × 686 thumbnail. Refreshing restored the signed-in session and the Firestore-backed photo; the gallery showed one ready photo. This generated fixture remains as demo data. No access token or private signed URL was copied into the repository.

Analytics was verified on 2026-12-13 after [PR #3](https://github.com/ozankrds/luma-gallery/pull/3) passed [checks and OIDC plans](https://github.com/ozankrds/luma-gallery/actions/runs/49113076115) and its merge triggered a [successful deployment](https://github.com/ozankrds/luma-gallery/actions/runs/49115551590). After allowing analytics, the authenticated browser uploaded another generated fixture as **Analytics demo**. The gallery reached two ready photos. GA4 Realtime displayed `upload_photo = 1` and `thumbnail_generated = 1`, confirming the frontend custom event and the worker's runtime use of the vault credential. Enhanced measurement remains disabled; the debug flag is enabled for the recording.

![Actual GA4 Realtime events from the deployed gallery](docs/evidence/ga4-realtime.jpg)

The following initial account-access steps were performed manually before Terraform authentication was available:

| Date | Manual step | Justification |
|---|---|---|
| 2026-12-12 | Root-account MFA setup by the account owner | Secures the initial owner login; the owner enrolls and retains the authenticator secret privately. |
| 2026-12-12 | Create `luma-bootstrap`, assign its initial setup permissions and complete first sign-in/password reset | Provides the non-root identity needed to authenticate the first Terraform bootstrap. Its broad setup permissions must be removed or narrowed after deployment roles are ready; console credentials are never committed or managed in Terraform state. |
| 2026-12-12 | With the owner's explicit approval, disable billing on an unused existing Google project to free one billing-link quota slot | The billing account refused a sixth project link. The unused project and its data were retained; only its billing association was removed. The new Luma project and its billing link are managed by Terraform. |
| 2026-12-12 | Set public GitHub Actions repository variables through GitHub's API | Supplies account/project IDs, OIDC identity names and the frontend origin to workflows. These are public identifiers, not cloud credentials. Terraform creates cloud trust; Actions obtains short-lived credentials at runtime. |
| 2026-12-13 | University account sign-in through the official Azure CLI; configure public Entra identifier variables | The directory permits member app registration even though its admin-center page returned 401. Interactive user authentication bootstrapped Terraform's Microsoft Graph access. The five Luma identity resources were created with Terraform and stored in the private `luma/bootstrap/identity` state; no client secret or tenant-wide policy change was made. |
| 2026-12-13 | Create the dedicated Luma Gallery GA4 account, property and web stream in Analytics | The Analytics UI handles the owner's service-term acceptance. Property `569523190`, stream `16540277532` and public measurement ID `G-5CQ5Y7751V` target the deployed AWS origin. Enhanced measurement and optional data sharing are disabled. |
| 2026-12-13 | Owner creates the `luma-worker` Measurement Protocol credential and saves secret version 1 directly in Secret Manager | Terraform owns `ga4-api-secret`, its IAM and runtime reference. The owner initializes the payload outside Terraform so the credential does not enter state, source code or workflow settings. Enabled-version metadata and an in-memory GA4 debug-payload check were verified without saving the payload. |

Provider account creation, billing/student-credit activation and tenant administrator grants are manual prerequisites. The table records the actual Analytics and secret-payload exceptions. Budgets, state storage, application resources and OIDC trust have Terraform definitions. Google creates internal staging/build/Eventarc dependencies as part of the Terraform-managed function; they were not hand-created. Bootstrap initially used ignored local state only until its private backend existed; both initial bootstrap states have now been migrated. Console passwords and MFA enrollment secrets never enter application state.

## Submission evidence

- [x] Terraform-managed AWS/Google foundation, budget alerts and remote state verified.
- [x] Entra sign-in and backend rejection of missing, invalid and forged tokens verified; record them in the video.
- [x] Entra registrations and protected API deployed; live missing/invalid-token rejection and browser sign-in verified.
- [x] Signed-in upload and Firestore persistence verified across refresh; cross-user isolation is covered by authorization tests.
- [x] Real Storage → Eventarc → function → thumbnail flow verified with generated fixture; record the browser flow after sign-in setup.
- [ ] Private buckets and runtime secrets-vault access shown in the recording.
- [x] GA4 `upload_photo` and worker `thumbnail_generated` observed in Realtime; screenshot attached.
- [x] OIDC PR plans and merge deployments linked, including the protected API and Analytics update.
- [x] Actual AWS and Google Cloud cost screenshots attached, with reporting-delay caveats.
- [x] Demo video link added.
- [x] Solo project contribution recorded.
- [x] AWS/Google application infrastructure destroyed after recording; Google project billing disabled and project deletion requested on 2026-12-15.

**Demo video:** [Watch the Luma Gallery demo on YouTube](https://youtu.be/T3ak7kz6h08).

## Completed cloud cleanup

On 2026-12-15 the owner requested teardown to stop further project spending. GitHub's cloud workflow was disabled and `CLOUD_READY` set to `false` before removal, preventing a push from recreating the environment. Terraform applied reviewed deletion plans for the AWS application (17 resources), Google API (2), Google application (52), cross-cloud deployment federation (39), and Google bootstrap (10).

The teardown removed hosting, uploaded originals and thumbnails, Firestore, the event function, build images, the secret and the remote state bucket. State was backed up privately outside Git before deleting its backend. Final Google bootstrap cleanup used an ignored local copy of its configuration/state with deliberate deletion guards relaxed only in that copy; the repository retains its normal safeguards. Google-managed staging resources are covered by deleting the dedicated project. Google reports `DELETE_REQUESTED` and `billingEnabled: false`.

AWS API checks found no Lambda functions, S3 buckets, CloudFront distributions, or remaining Luma roles/log groups; checks in the deployment region also found no EC2 instances, NAT gateways, EBS volumes or Elastic IP allocations. The free AWS budget and account login remain, as do the Entra app registrations and GA4 reporting property. Other Google projects were not modified. Historical charges may still arrive after teardown. [Cleanup evidence](docs/evidence/cleanup-2026-12-15.json) records the verification results.

| Member | Contribution |
|---|---|
| Ozan | Sole project member: chose the gallery and AWS/Google Cloud scope; set up account access and MFA; completed Microsoft sign-in, Analytics terms and private secret initialization; verified the running app; recorded and uploaded the demo video. Implementation, Terraform, CI/CD and technical checks were developed with Codex assistance. |

See [security and operational notes](docs/security.md) for limitations and planned controls.
