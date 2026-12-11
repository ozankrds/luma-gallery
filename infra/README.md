# Infrastructure milestone (pending)

These directories reserve the structure for Terraform. They do not currently contain deployable Terraform and no cloud resources have been created.

- `bootstrap/`: budget alerts first, private remote state, GitHub OIDC trust.
- `azure/`: resource group, Free Static Web App, Entra registrations and permissions.
- `gcp/`: APIs, IAM identities, registry, Firestore, private buckets, API, upload-event function, Secret Manager.

See `docs/cloud-setup.md` for dependencies and the order in which these stacks will be implemented. Do not treat an empty directory or a successful application check as Terraform compliance.
