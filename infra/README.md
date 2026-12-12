# Infrastructure milestone (in progress)

Both bootstrap stacks were applied on 2026-12-12. AWS confirmed the USD 5 monthly budget and three email subscriptions. Google confirmed the dedicated project, TRY 100 project-scoped budget/email channel and private versioned state bucket. Both bootstrap states were migrated to GCS with separate prefixes and no-change plans. Website/runtime infrastructure and OIDC deployment identities are in progress.

- `bootstrap/aws/`: verified USD 5 account budget, state in `luma/bootstrap/aws-budget`.
- `bootstrap/gcp/`: dedicated project, TRY-denominated budget, email channel and private versioned state bucket, state in `luma/bootstrap/gcp`.
- `aws/`: private S3 frontend bucket, HTTPS Lambda frontend, optional CloudFront/OAC (currently blocked by new-account verification).
- `gcp/`: APIs, IAM identities, registry, Firestore, private buckets, upload-event function and Secret Manager. `gcp/api/` deploys the Cloud Run API after Entra and image configuration.
- `identity/`: the assignment's required Entra app registrations and permissions, through the Microsoft Graph (`azuread`) provider. This does not provision Azure hosting resources.

Entra ID is an identity requirement independent of the two hosting providers. GitHub deployments will authenticate to AWS using OIDC and to Google Cloud using Workload Identity Federation; no S3 deployment token or Azure deployment identity is needed. If identity Terraform is automated in GitHub, its Microsoft Graph identity needs separate federated trust and narrowly scoped permissions.

See `docs/cloud-setup.md` for dependencies and the order in which these stacks will be implemented. Do not treat an empty directory or a successful application check as Terraform compliance.
