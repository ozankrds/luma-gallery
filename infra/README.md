# Infrastructure milestone (in progress)

The first [AWS budget Terraform stack](bootstrap/aws/README.md) was applied on 2026-12-12. AWS confirmed the USD 5 monthly amount, all three alert thresholds and the chosen email subscription for each alert. Application infrastructure, the Google budget, shared remote state and deployment identities are still pending. No application hosting has been created.

- `bootstrap/aws/`: account-wide USD 5 budget first; temporary local bootstrap state followed by required GCS migration. Google budget, shared remote state and GitHub OIDC trust are next.
- `bootstrap/gcp/`: dedicated project, project-scoped budget in the billing currency, explicit email channel, and private versioned state bucket. Code and a create-only plan are prepared; apply and state migration are pending verification.
- `aws/`: private S3 frontend bucket, CloudFront distribution, Origin Access Control, cache and security-header policies.
- `gcp/`: APIs, IAM identities, registry, Firestore, private buckets, API, upload-event function, Secret Manager.
- `identity/`: the assignment's required Entra app registrations and permissions, through the Microsoft Graph (`azuread`) provider. This does not provision Azure hosting resources.

Entra ID is an identity requirement independent of the two hosting providers. GitHub deployments will authenticate to AWS using OIDC and to Google Cloud using Workload Identity Federation; no S3 deployment token or Azure deployment identity is needed. If identity Terraform is automated in GitHub, its Microsoft Graph identity needs separate federated trust and narrowly scoped permissions.

See `docs/cloud-setup.md` for dependencies and the order in which these stacks will be implemented. Do not treat an empty directory or a successful application check as Terraform compliance.
