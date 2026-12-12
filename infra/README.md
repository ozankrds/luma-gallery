# Infrastructure milestone (pending)

These directories reserve the structure for Terraform. They do not currently contain deployable Terraform and no cloud resources have been created.

- `bootstrap/`: AWS and Google Cloud budget alerts first, private remote state, GitHub OIDC trust.
- `aws/`: private S3 frontend bucket, CloudFront distribution, Origin Access Control, cache and security-header policies.
- `gcp/`: APIs, IAM identities, registry, Firestore, private buckets, API, upload-event function, Secret Manager.
- `identity/`: the assignment's required Entra app registrations and permissions, through the Microsoft Graph (`azuread`) provider. This does not provision Azure hosting resources.

Entra ID is an identity requirement independent of the two hosting providers. GitHub deployments will authenticate to AWS using OIDC and to Google Cloud using Workload Identity Federation; no S3 deployment token or Azure deployment identity is needed. If identity Terraform is automated in GitHub, its Microsoft Graph identity needs separate federated trust and narrowly scoped permissions.

See `docs/cloud-setup.md` for dependencies and the order in which these stacks will be implemented. Do not treat an empty directory or a successful application check as Terraform compliance.
