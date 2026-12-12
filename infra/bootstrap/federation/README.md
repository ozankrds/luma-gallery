# GitHub OIDC bootstrap

Apply once with local temporary AWS credentials and Google ADC after both budgets, remote state, AWS hosting and the Google foundation exist. Copy the backend/variable examples to ignored real files, initialize, review a saved plan and apply. Keep this root separate from application deployment.

The root creates AWS GitHub OIDC roles and Google Workload Identity Federation. It never creates cloud access keys or Google service-account keys. AWS trust uses this repository's immutable owner/repository IDs in the subject, because the repository was created after GitHub's July 2026 rollout. Google verifies immutable IDs, the `cloud.yml` workflow path, event and ref, with separate plan/deployment identities. Fork PRs receive application checks only; the workflow grants cloud planning access only to same-repository PRs. Never use `pull_request_target` for untrusted code.

The planning identities read application infrastructure. Google can read application state, list backend objects and create/delete application lock files, but its explicit state bindings do not permit overwriting state contents. Plan access to infrastructure metadata is still sensitive; only trusted repository contributors should open branches here. No secret payload is put into Terraform state.

Deployment on `main` is privileged. The Google deployment identity can manage infrastructure and IAM inside the dedicated Luma project; it has no billing-account or organization role. Project IAM administration also makes project-level trust changes possible. AWS deployment can change the designated frontend bucket/function/log group and pass only its existing execution role; execution-role/OIDC permission changes require the local bootstrap operator. These permissions are appropriate for an isolated assignment project, not a production shared environment.

Set these **public GitHub Actions repository variables**, using Terraform outputs and the actual frontend origin:

| Variable | Value |
|---|---|
| `CLOUD_READY` | `true` after the bootstrap is verified |
| `GCP_PROJECT_ID` | Dedicated Luma project ID |
| `TF_STATE_BUCKET` | Private state bucket name |
| `AWS_ACCOUNT_ID` | Expected AWS account ID |
| `FRONTEND_ORIGIN` | Exact HTTPS `infra/aws` frontend URL, no trailing slash |
| `GCP_WIF_PROVIDER` | `google_wif_provider` output |
| `GCP_PLAN_SERVICE_ACCOUNT` | `google_plan_service_account` output |
| `GCP_DEPLOY_SERVICE_ACCOUNT` | `google_deploy_service_account` output |
| `AWS_PLAN_ROLE_ARN` | `aws_plan_role` output |
| `AWS_DEPLOY_ROLE_ARN` | `aws_deploy_role` output |
| `ENTRA_TENANT_ID`, `ENTRA_API_CLIENT_ID`, `ENTRA_SPA_CLIENT_ID` | Required real Entra identifiers when identity is ready |
| `GA4_MEASUREMENT_ID` | GA4 web stream identifier after setup |

The GA4 API secret belongs only in Google Secret Manager, never in GitHub variables. Google Actions' generated `gha-creds-*.json` files are excluded from Git, Docker and Cloud Build uploads.

`cloud.yml` calls application/static checks first. Trusted PRs then plan the three application stacks against remote state. A push/merge to main applies reviewed application plans, builds the API in Cloud Build with the dedicated build identity, deploys its immutable digest through Terraform and uploads the production frontend to private S3. Until all three Entra IDs exist, API deployment is explicitly deferred and sign-in stays disabled; the job summary says that the assignment demo is incomplete. Run a full PR/main cycle after configuring identity and GA4 before recording.

The workflow manages application stacks, not billing bootstrap or OIDC trust. Reapply these guarded bootstrap roots locally for their changes. Record actual pipeline URLs and cloud checks in README; static validation alone does not demonstrate OIDC.

References: [GitHub immutable subjects](https://github.blog/changelog/2026-04-23-immutable-subject-claims-for-github-actions-oidc-tokens/), [Google deployment federation](https://cloud.google.com/iam/docs/workload-identity-federation-with-deployment-pipelines), [AWS GitHub federation](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_roles_providers_create_oidc.html).
