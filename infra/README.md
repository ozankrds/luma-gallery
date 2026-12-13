# Infrastructure milestone (in progress)

Both budget/bootstrap stacks were applied on 2026-12-12 and migrated to GCS with separate prefixes. AWS confirmed the USD 5 budget and Google confirmed the TRY 100 project-scoped budget/email channel. AWS hosting, the Google foundation, OIDC trust, Entra registrations and the protected API are now deployed. Missing/invalid-token rejection and CORS passed; interactive sign-in and GA4 verification remain pending.

- `bootstrap/aws/`: verified USD 5 account budget, state in `luma/bootstrap/aws-budget`.
- `bootstrap/gcp/`: dedicated project, TRY-denominated budget, email channel and private versioned state bucket, state in `luma/bootstrap/gcp`.
- `bootstrap/federation/`: repository-restricted AWS/Google OIDC identities, state in `luma/bootstrap/federation`.
- `aws/`: private S3 frontend bucket, HTTPS Lambda frontend, optional CloudFront/OAC (currently blocked by new-account verification).
- `gcp/`: APIs, IAM identities, registry, Firestore, private buckets, upload-event function and Secret Manager, state in `luma/application/gcp`. `gcp/api/` owns the deployed Cloud Run API, state in `luma/application/gcp-api`.
- `identity/`: the required Entra registrations, service principals and delegated scope through the Microsoft Graph (`azuread`) provider, state in `luma/bootstrap/identity`. This provisions no Azure hosting resource and changes no tenant-wide setting.

Entra ID is an identity requirement independent of the two hosting providers. GitHub deployments authenticate to AWS using OIDC and to Google Cloud using Workload Identity Federation. Entra registration bootstrap uses the authorized directory operator's CLI login; GitHub receives no Microsoft Graph directory-write identity.

See `docs/cloud-setup.md` for dependencies and remaining browser/analytics/demo checks. Successful static validation alone does not prove sign-in, IAM, billing or analytics delivery.
