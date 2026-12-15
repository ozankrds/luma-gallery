# Cloud setup and recreation

**Environment retired on 2026-12-15.** The demo was recorded and linked in README before Terraform teardown. The dedicated Google project now has billing disabled and deletion requested; the AWS application was removed. These steps document the original setup and how to recreate the architecture. The old remote state bucket no longer exists, and GitHub deployments are disabled (`CLOUD_READY=false`). Recreate and verify bootstrap state, budgets and federation before deliberately enabling deployment again. See README's completed cleanup section for details.

AWS HTTPS hosting, the protected Google API, Firestore/private storage and the real upload-event function are deployed. Both budget/bootstrap stacks were verified on 2026-12-12 and migrated to private versioned GCS remote state. On 2026-12-13 Terraform created the two required Entra registrations and service principals in the authorized university directory. The owner completed Microsoft sign-in, and generated browser uploads produced private thumbnails and persisted across refresh. API health, missing/invalid/forged-token rejection and exact-origin CORS passed. GA4 Realtime received the frontend custom event and the worker event using its vault credential. GitHub OIDC plans/deployments and actual cost screenshots are linked in README. The demo recording and subsequent cleanup remain pending. The detailed steps below explain deployment dependencies. Do not put passwords, service-account JSON keys or access tokens in this repository or chat.

## 1. Check account access and set budgets

You need:

- An AWS account with permission to manage Budgets, IAM, S3 and CloudFront. Prefer short-lived AWS CLI credentials through IAM Identity Center when available; never use root credentials for deployments.
- Access to a Microsoft Entra tenant where app registration is allowed. A Microsoft personal account alone does not guarantee these permissions. Ask the course administrator if your university tenant blocks registrations or consent.
- A Google Cloud account with billing/student credits enabled and permission to create a dedicated project and manage its IAM policies.
- Repository admin access to `ozankrds/luma-gallery`.
- A GA4 property and web data stream, or permission to create them.

The hosting providers are **AWS and Google Cloud**. Microsoft Entra ID remains mandatory for user authentication, but no Azure subscription resources, hosting or storage are part of this architecture. Existing Entra access can be used independently of where the app is hosted.

Deployment status on 2026-12-12: AWS CloudShell reported account verification pending, so the AWS budget was applied from local PowerShell using the temporary `luma-bootstrap` session. S3 and CloudFront list APIs responded; that alone does not verify permission to create a CloudFront distribution. The AWS budget and all three email subscribers were verified through the API. Google initially rejected the new project's billing link because five projects were already linked; with the owner's explicit approval, billing was removed from one unused project, retaining that project and its data, then Terraform linked the dedicated Luma project. Its TRY 100 budget and notification recipient were verified before the private state bucket was created. The ADC quota project is now configured. Application infrastructure is in progress.

Before creating application resources, apply a small Terraform budget bootstrap for an AWS account budget and a Google billing-account/project budget equivalent to USD 5 in the account currency. Google budget notifications can use billing administrators/users; AWS uses a nominated notification email. Verify delivery recipients. Budgets are alerts, not hard caps. Account creation and billing activation remain manual prerequisites.

**Remaining guided setup:** record the demo, add its instructor-accessible URL to README, then destroy the environment when the recording is verified. Both generated **First light** and **Analytics demo** images are ready in the live gallery. AWS/Google authentication, budgets, the dedicated project, Entra registrations, the protected API, GA4 and the vault credential are configured. Actual AWS/Google cost screenshots and the solo contribution are recorded in README. Follow `demo-checklist.md` for the recording and `ga4-setup.md` to reproduce the analytics stage.

## 2. Install and authenticate the CLIs

### Browser-only option: AWS CloudShell

The AWS Management Console is the browser website. For this assignment, the cloud resources must still be described and created with Terraform. AWS CloudShell provides a terminal inside the browser where we can run that Terraform, instead of running PowerShell on the student's computer. The required CI/CD will later run Terraform in GitHub Actions.

1. Sign in to the AWS Console as `luma-bootstrap` and open **CloudShell**, using the console search or the CloudShell icon.
2. Use a standard CloudShell session in `eu-central-1` (Frankfurt); no VPC customization is required.
3. Verify the session with `aws sts get-caller-identity`. The ARN should end in `user/luma-bootstrap`. CloudShell supplies temporary credentials automatically, so no local `aws login`, named profile or access key is needed.
4. Check `terraform version`. If Terraform is absent, install the pinned CLI in the CloudShell environment from HashiCorp's official release, verifying its checksum. The Windows installation is separate.
5. Clone the assignment repository into persistent home-directory storage, or reuse the existing clone if it is already present. Do not discard an existing checkout or its state. Copy `infra/bootstrap/aws/cloudshell.tfvars.example` to `terraform.tfvars` in that directory and enter the real account ID and notification email. `aws_profile = null` tells the provider to use CloudShell credentials.
6. Keep large provider downloads outside the limited persistent home storage: for a Bash session, set `export TF_DATA_DIR=/tmp/luma-terraform-data` before initialization. This directory is disposable; rerun `terraform init` when starting a fresh environment. Bootstrap `terraform.tfstate` still belongs in the persistent repository directory until remote-state migration; do not move it into `/tmp`.
7. Follow the budget stack's init, plan review and apply steps. Do not create the budget, S3 hosting bucket or CloudFront distribution through point-and-click resource wizards as a substitute for Terraform.

Opening the CloudShell environment is an account-access/bootstrap step, not application hosting. Record its actual use in the README's manual bootstrap exceptions when the student opens it. The initial local state must still be migrated to the planned private remote backend. See [AWS CloudShell](https://docs.aws.amazon.com/cloudshell/latest/userguide/welcome.html).

### Alternative: local Windows tools

Install Terraform, AWS CLI v2, Google Cloud CLI and Docker Desktop using their official installers. Node, Python and Git are needed for the application. Terraform, `aws`, `gcloud` and Docker must be verified as installed before deployment. Entra registration automation separately needs a Microsoft Graph authentication method supported by the `azuread` Terraform provider; Azure CLI is one option for that identity-only step, not an application hosting dependency.

For the standalone AWS account, root MFA and the initial `luma-bootstrap` console login are already set up. Authenticate using browser-based CLI login, without creating access keys. From a new PowerShell window in the repository root:

```powershell
./scripts/connect-aws.ps1
```

Select `luma-bootstrap` in the browser. This script configures `luma-login` for interactive authentication and `luma-terraform` with a standard `credential_process` that obtains temporary credentials through the CLI. It checks the signed-in user with STS. Passwords, access keys and MFA codes are not written to the repository or profile configuration. Complete this before configuring the [AWS budget stack](../infra/bootstrap/aws/README.md).

The underlying AWS commands, if running them manually instead of the script, are:

```powershell
aws login --profile luma-login --region eu-central-1
aws configure set credential_process "aws configure export-credentials --profile luma-login --format process" --profile luma-terraform
aws configure set region eu-central-1 --profile luma-terraform
aws sts get-caller-identity --profile luma-terraform
```

Do not run the credential-export subcommand on its own or copy its output into files/chat; Terraform reads its temporary credentials internally. If a session expires, rerun the login script. This interactive bootstrap is distinct from GitHub Actions, which will use OIDC.

If using an existing organizational IAM Identity Center account instead, the alternative login flow is:

```powershell
# If IAM Identity Center access has been configured:
aws configure sso --profile luma
aws sso login --profile luma
aws sts get-caller-identity --profile luma
```

Google Cloud authentication comes next, after the AWS budget is verified:

```powershell
gcloud auth login
gcloud auth application-default login
```

Do not create an AWS organization just to match the alternative SSO example. Select the intended AWS profile and Google project explicitly once their identifiers are known. Verify the AWS caller account with STS before every first apply. Local user credentials are for bootstrap only. GitHub Actions will use OIDC federation.

## 3. Terraform bootstrap and remote state

The `infra/bootstrap` stack will create AWS and Google Cloud budgets first, then a private, versioned state bucket with public-access prevention and restricted IAM. Use separate state prefixes for AWS, Google Cloud and Entra identity stacks. The GCS backend supplies state locking. Both cloud stacks can use the same remote backend with different prefixes. Even AWS-only plans therefore need Google credentials to access remote state.

The initial backend cannot store its state in a bucket that does not yet exist. Bootstrap locally, then migrate bootstrap state to GCS using `terraform init -migrate-state`. Never commit local state or plan files. Bootstrap must also define GitHub OIDC identities and federated trust on both providers; initial user credentials are required to create that trust.

Enforce the exact GitHub repository and trusted refs/environments in trust policies. Use a read-only planning identity where practical and a protected deployment environment for changes. Do not give fork PRs write credentials or run untrusted PR code with privileged `pull_request_target`.

## 4. AWS frontend and required Entra identity

**Deadline adjustment:** CloudFront creation was attempted and rejected by AWS account verification on 2026-12-12. The default hosting path is now a small Python Lambda serving private S3 build files through its HTTPS function URL, using runtime IAM rather than stored credentials. The optional CloudFront configuration below can be enabled after verification. Use the actual `frontend_url` output for Entra redirects and Google CORS regardless of hosting mode.

The `infra/aws` stack will define:

- A private S3 bucket for the built React frontend, with Block Public Access enabled, bucket-owner-enforced ownership and server-side encryption.
- A CloudFront distribution with the default `cloudfront.net` hostname/certificate, HTTPS redirect, a default root object of `index.html`, compression and a deliberate cache policy. No paid domain or always-on server is needed.
- Origin Access Control (OAC), configured to always sign origin requests, and an S3 bucket policy allowing reads only by this distribution. Use the bucket REST endpoint, not S3 website hosting.
- A response-headers policy for browser security headers. Serve `index.html` with revalidation and hashed `/assets/` files with long-lived immutable caching. The current app has no client-side path routes, so it does not require a blanket 403/404-to-200 rewrite; missing assets must remain errors.
- IAM policies restricting the GitHub deployment role to this bucket, this distribution's invalidations, and necessary Terraform operations.

GitHub Actions will use AWS OIDC role assumption, upload `frontend/dist/` to S3 with correct MIME/cache headers, and invalidate `/index.html` (and `/` where cached). AWS infrastructure remains Terraform-managed. Build/upload is application deployment, not a manual infrastructure exception. No persistent frontend deployment token is needed.

The separate `infra/identity` stack uses the Microsoft Graph (`azuread`) provider to define the assignment's required two Entra application registrations:

1. API registration: expose `api://API_CLIENT_ID/Photos.ReadWrite`, with access token version 2.
2. SPA registration: single-tenant browser app using authorization code + PKCE, delegated permission to that scope, and redirect URLs for `http://localhost:5173/` and the deployed HTTPS AWS frontend origin with a trailing `/`, matching MSAL's callback configuration.

If organizational policy requires admin consent, the tenant administrator must grant it. Record the manual consent in the README. The API expects `aud` equal to the API client ID GUID, the tenant-specific v2 issuer, and `azp` equal to the SPA client ID. It does not use Microsoft Graph tokens.

The Entra registrations use no SPA client secret. Use interactive Microsoft Graph authorization for the initial identity bootstrap, then federated trust if identity Terraform is automated in GitHub. Keep all infrastructure state private: marking a value `sensitive` only masks output and does not keep it out of state. The application's real secret is the optional GA4 Measurement Protocol API secret stored in Google Secret Manager; configure it for the vault demonstration in the final deployment.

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

Application resources will be bootstrapped in stages to resolve dependencies: create the AWS frontend origin and Entra IDs, prepare Google APIs and registry, build and push the API image, then deploy runtime resources with that immutable image digest and the AWS frontend origin in CORS. Finally build the frontend with the resulting API URL and upload it to S3 through the OIDC-authenticated pipeline. Do not deploy a placeholder container that silently lacks required configuration.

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

The cloud CI/CD workflow calls application checks/static validation, runs remote-state application plans on trusted same-repository PRs, and deploys on main. AWS uses GitHub OIDC roles; Google Cloud uses Workload Identity Federation. See `infra/bootstrap/federation/README.md` for trust restrictions and public repository variables. Until Entra IDs are configured, the job explicitly defers API deployment and keeps browser sign-in disabled. Demonstrate a full PR/main cycle with the completed application before submission.

## 7. Verify the actual cloud behavior

Test sign-in in a fresh browser session; an unauthenticated `/api/photos` request must get 401. Upload one image, find its Firestore record, observe a finalized event and function log, and verify the thumbnail appears. Verify another user's token cannot access the record. Confirm both buckets reject an unsigned public read.

In GA4, allow analytics in the gallery, upload a new photo and inspect `upload_photo` in real-time/DebugView. Do not count a local console log as evidence of GA4 delivery. Browser privacy extensions and property settings can affect delivery.

Run and link one PR Terraform plan and one main deployment. Capture genuine cost screenshots from AWS and Google Cloud and the Secret Manager page without revealing a secret value. Verify an unsigned request to the frontend's S3 origin is denied while the Lambda HTTPS URL serves the interface.

## 8. Record and clean up

Use the nine-minute script in `demo-checklist.md`. Confirm the recording can be opened by the instructor, then add its link to README.

Destroy application stacks after recording, deliberately emptying only the designated application buckets if Terraform requires it. CloudFront must be disabled and finish propagating before deletion; allow time for Terraform to complete this. Keep state until application destruction finishes. Then remove leftover registry/build images, secret versions, logs and bootstrap resources as appropriate. Do not delete state first or remove existing resources in unrelated projects. Keep the required Entra registrations until the demo is complete; remove them deliberately if no longer needed.

## Official references

- [CloudFront private S3 origins and OAC](https://docs.aws.amazon.com/AmazonCloudFront/latest/DeveloperGuide/private-content-restricting-access-to-s3.html)
- [AWS Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html)
- [MSAL authentication flows and PKCE](https://learn.microsoft.com/en-us/entra/msal/msal-authentication-flows)
- [Cloud Storage signed URLs](https://cloud.google.com/storage/docs/access-control/signed-urls)
- [Storage events and Cloud Run functions](https://cloud.google.com/run/docs/tutorials/trigger-functions-storage)
- [Terraform Eventarc triggers](https://cloud.google.com/eventarc/docs/creating-triggers-terraform)
- [Firestore quotas](https://cloud.google.com/firestore/quotas)
