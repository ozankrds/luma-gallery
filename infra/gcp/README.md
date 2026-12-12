# Google application foundation and upload function

Apply this root after both budget bootstraps and AWS hosting. It owns APIs, service identities, least-privilege runtime IAM, private originals/thumbnails/build-source buckets, Firestore, Artifact Registry, a Secret Manager secret container and the storage-finalized function. `api/` is a separate state/deployment stage so the real Entra IDs and immutable API image can be configured later without deploying a dummy API.

1. Copy `backend.hcl.example` and `terraform.tfvars.example` to the ignored real files; enter the dedicated project and exact CloudFront origin.
2. Authenticate with Google ADC, then run `terraform init -backend-config=backend.hcl -lockfile=readonly`.
3. Run `terraform plan -out=foundation.tfplan`, review all changes, then `terraform apply foundation.tfplan`.
4. Securely initialize `ga4-api-secret` with the GA4 Measurement Protocol secret in Secret Manager. Terraform deliberately does not create secret versions. Set `ga4_measurement_id` afterward to enable the optional worker analytics event. The frontend custom event is configured separately.
5. Build the API using `cloudbuild.yaml` from the repo root, with the dedicated `luma-build` account, the private source bucket and `_IMAGE` substitution. `.gcloudignore` excludes local configuration, credentials, state, plans and unrelated source. Inspect `gcloud meta list-files-for-upload` before the first build. Cloud Build uses a short-lived build worker, never an always-on VM.
6. Resolve the resulting Artifact Registry image digest. Apply `api/` with that digest, the three real Entra IDs and the CloudFront origin. Its Cloud Run service scales to zero, enforces Entra within FastAPI and permits browser network access. Never use `APP_ENV=local` in a cloud deployment.

The API signs ten-minute PUT/GET URLs with its service account using IAM Credentials; no private key is created. The worker has no signing rights. The event trigger has a separate service account and only invocation/event-reception rights. The build account can read the designated source bucket and the exact Google-managed `gcf-v2-sources-PROJECT_NUMBER-REGION` staging bucket, write the designated image repository and send build logs, but cannot read Terraform state. Cloud Functions creates internal staging/build/trigger dependencies as part of the Terraform-managed function; these are service-managed resources, not manually created application resources.

The secret value is never in Terraform state or environment variables. The worker reads it at runtime only when the GA4 measurement ID is configured. Do not display the secret value in the recording.

Photo buckets are private, single-region and have soft-delete disabled for predictable assignment cleanup. Photo objects persist until deletion in the app or environment teardown; they are not automatically expired underneath Firestore metadata. Source archives expire after seven days; Artifact Registry removes old images while retaining the latest three versions. The 5 MiB upload limit and 100-photo per-user cap are best-effort application limits, not hard billing caps.

For cleanup, destroy `api/` first, then this root, then AWS hosting and the bootstrap states deliberately. `force_destroy` empties only the three application buckets. Do not destroy the private state bucket before all application stacks are removed. Google-managed service identities and enabled APIs persist until the dedicated project is deleted, as documented by the provider.

References: [Storage event Terraform example](https://registry.terraform.io/providers/hashicorp/google/latest/docs/resources/cloudfunctions2_function#example-usage---cloudfunctions2-basic-gcs), [Cloud Run function runtimes](https://cloud.google.com/functions/docs/runtime-support), [service identity lifecycle](https://registry.terraform.io/providers/hashicorp/google-beta/latest/docs/resources/project_service_identity).
