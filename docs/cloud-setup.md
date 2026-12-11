# Cloud setup: the next milestone

The application runs locally now. This document defines the deployment order; it is not a claim that Terraform or cloud deployment is complete. We will implement and execute the steps together using your account identifiers. Do not put passwords, service-account JSON keys or access tokens in this repository or chat.

## 1. Check account access and set budgets

You need:

- An Azure subscription, preferably Azure for Students or available course credits.
- Access to a Microsoft Entra tenant where app registration is allowed. A Microsoft personal account alone does not guarantee these permissions. Ask the course administrator if your university tenant blocks registrations or consent.
- A Google Cloud account with billing/student credits enabled and permission to create a dedicated project and manage its IAM policies.
- Repository admin access to `ozankrds/luma-gallery`.
- A GA4 property and web data stream, or permission to create them.

Before creating application resources, apply a small Terraform budget bootstrap for an Azure subscription alert and Google billing-account/project alert equivalent to USD 5 in the account currency. Google budget notifications can use billing administrators/users; Azure uses a nominated notification email. Verify delivery recipients. Budgets are alerts, not hard caps. Account creation and billing activation remain manual prerequisites.

**Information for the next guided step:** whether each account exists, whether credits are active, and whether Entra app registration is allowed. Public subscription/project/tenant IDs can be collected later when writing Terraform variables.

## 2. Install and authenticate the CLIs

Install Terraform, Azure CLI, Google Cloud CLI and Docker Desktop using their official installers. Node, Python and Git are needed for the application. At the time this scaffold was created, Terraform, `az`, `gcloud` and Docker had not been verified as installed on the development computer.

Authenticate locally using interactive user login; do not create long-lived service-account keys:

```powershell
az login
az account show
gcloud auth login
gcloud auth application-default login
```

Select the intended subscription and project explicitly once their identifiers are known. Local user credentials are for bootstrap only. GitHub Actions will use OIDC federation.

## 3. Terraform bootstrap and remote state

The `infra/bootstrap` stack will create budgets first, then a private, versioned state bucket with public-access prevention and restricted IAM. Use separate state prefixes for Azure and Google application stacks. The GCS backend supplies state locking. Both cloud stacks can use the same remote backend with different prefixes.

The initial backend cannot store its state in a bucket that does not yet exist. Bootstrap locally, then migrate bootstrap state to GCS using `terraform init -migrate-state`. Never commit local state or plan files. Bootstrap must also define GitHub OIDC identities and federated trust on both providers; initial user credentials are required to create that trust.

Enforce the exact GitHub repository and trusted refs/environments in trust policies. Use a read-only planning identity where practical and a protected deployment environment for changes. Do not give fork PRs write credentials or run untrusted PR code with privileged `pull_request_target`.

## 4. Azure frontend and Entra identity

The `infra/azure` stack will define a resource group, a Free Static Web App, and two Entra application registrations:

1. API registration: expose `api://API_CLIENT_ID/Photos.ReadWrite`, with access token version 2.
2. SPA registration: single-tenant browser app using authorization code + PKCE, delegated permission to that scope, and redirect URLs for `http://localhost:5173` and the deployed Static Web App origin.

If organizational policy requires admin consent, the tenant administrator must grant it. Record the manual consent in the README. The API expects `aud` equal to the API client ID GUID, the tenant-specific v2 issuer, and `azp` equal to the SPA client ID. It does not use Microsoft Graph tokens.

The frontend deployment mechanism must keep its deployment credential in a vault, retrieve it at runtime after Azure OIDC login, and mask it in logs, or use a supported direct GitHub identity deployment policy. Never add a permanent deployment token as plain text to YAML. Any secret written by Terraform is also present in state unless a provider-supported write-only/ephemeral mechanism is used; protect state accordingly.

## 5. Google Cloud application resources

The `infra/gcp` stack will define:

- Required APIs/service identities for Cloud Run, Cloud Functions v2, Cloud Build, Artifact Registry, Storage, Firestore, Secret Manager, IAM Credentials, Eventarc, Pub/Sub and logging.
- A small private Artifact Registry repository and image cleanup policy.
- Firestore Native/Standard `(default)` database, with API-only access. No client-side Firestore access or permissive Firebase rules.
- Separate private original, thumbnail and function-source buckets: uniform access, public-access prevention, lifecycle rules and CORS for the exact frontend origin.
- Runtime service accounts for the API, function, build and event trigger.
- Cloud Run API with min instances 0 and max instances 2, public network reachability, and mandatory Entra authorization inside FastAPI.
- Cloud Run function (Cloud Functions v2), entry point `process_photo`, source `worker/`, max instances 2, min instances 0, and object-finalized trigger restricted to the originals bucket.
- Explicit IAM bindings: API Firestore access and access to its two buckets; API permission to `signBlob` as its signing identity; worker Firestore access, originals read/delete and thumbnail write/delete; Storage service agent Pub/Sub publisher; trigger event receiver and function invoker; build identity only the roles needed to build/deploy.
- Secret Manager secret for a GA4 Measurement Protocol API secret. Insert the secret payload securely outside Terraform state and list that manual payload initialization in the README; Terraform creates the secret container and IAM.

Storage CORS must allow `PUT` from the frontend with `Content-Type` and `x-goog-if-generation-match`, and allow read access where required. The signed upload includes a generation precondition of `0` to reject overwrites. Browsers receive ten-minute signed links, never bucket credentials.

The worker checks the actual object size, reservation size, MIME type and decoded image. The browser/API enforce the 5 MiB limit before upload; the worker enforces it again after storage finalization. Signed PUT URLs do not impose a pre-upload byte limit in this implementation. Lifecycle cleanup is needed for failed/orphan uploads and retained tombstones. Exclude cloud state from all application lifecycle rules.

## 6. Build, configure and deploy

Application resources will be bootstrapped in stages to resolve dependencies: create Azure origin/Entra IDs, prepare Google APIs and registry, build and push the API image, then deploy runtime resources with that immutable image digest. Finally build the frontend with the resulting API URL. Do not deploy a placeholder container that silently lacks required configuration.

API configuration is documented in `backend/.env.example`; these values are identifiers, not secrets. The API container is built with the repository root as its Docker build context:

```powershell
docker build -f backend/Dockerfile -t luma-gallery-api .
```

Worker environment:

```text
GOOGLE_CLOUD_PROJECT=project-id
ORIGINALS_BUCKET=originals-bucket
THUMBNAILS_BUCKET=thumbnails-bucket
GA4_MEASUREMENT_ID=G-XXXXXXXXXX
GA4_API_SECRET_VERSION=projects/PROJECT_NUMBER/secrets/ga4-api-secret/versions/latest
```

The last two settings enable an optional aggregate `thumbnail_generated` server event, demonstrating a real vault read. The secret payload is never an environment variable. The assignment's required frontend event is `upload_photo` and is independent of this server event.

Set the public frontend build variables from `frontend/.env.example`, with `VITE_AUTH_MODE=entra`. No `VITE_` variable may contain a secret. GA4 measurement IDs, Entra application IDs and tenant IDs are public configuration. Build-time variables require a rebuild after any change.

The cloud CI/CD workflow will run Terraform format/validation and remote-state plans on PRs, then build/deploy on main. The current `checks.yml` only tests application code; cloud workflows must be added before submission.

## 7. Verify the actual cloud behavior

Test sign-in in a fresh browser session; an unauthenticated `/api/photos` request must get 401. Upload one image, find its Firestore record, observe a finalized event and function log, and verify the thumbnail appears. Verify another user's token cannot access the record. Confirm both buckets reject an unsigned public read.

In GA4, allow analytics in the gallery, upload a new photo and inspect `upload_photo` in real-time/DebugView. Do not count a local console log as evidence of GA4 delivery. Browser privacy extensions and property settings can affect delivery.

Run and link one PR Terraform plan and one main deployment. Capture genuine cost screenshots from both providers and the secrets-vault page without revealing a secret value.

## 8. Record and clean up

Use the nine-minute script in `demo-checklist.md`. Confirm the recording can be opened by the instructor, then add its link to README.

Destroy application stacks after recording, deliberately emptying only the designated application buckets if Terraform requires it. Keep state until application destruction finishes. Then remove leftover registry/build images, secret versions, logs and bootstrap resources as appropriate. Do not delete state first or remove existing resources in unrelated projects.

## Official references

- [Azure Static Web Apps plans](https://learn.microsoft.com/en-us/azure/static-web-apps/plans)
- [MSAL authentication flows and PKCE](https://learn.microsoft.com/en-us/entra/msal/msal-authentication-flows)
- [Cloud Storage signed URLs](https://cloud.google.com/storage/docs/access-control/signed-urls)
- [Storage events and Cloud Run functions](https://cloud.google.com/run/docs/tutorials/trigger-functions-storage)
- [Terraform Eventarc triggers](https://cloud.google.com/eventarc/docs/creating-triggers-terraform)
- [Firestore quotas](https://cloud.google.com/firestore/quotas)
