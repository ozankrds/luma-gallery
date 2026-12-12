# Google Cloud budget, project and remote-state bootstrap

This stack creates a dedicated Luma Gallery project, connects it to an existing billing account, enables six administrative APIs, configures a project-scoped monthly budget and one email notification channel, then creates a private, versioned state bucket. It creates no Cloud Run service, function, database or application photo bucket.

The project, quota/API setup and email notification channel are administrative prerequisites for the budget. The Budgets API requires a quota project when using user Application Default Credentials. Application infrastructure waits until the budget exists; the state bucket explicitly depends on it. All these resources are defined in Terraform, including the prerequisite project.

## Inputs and authentication

Run `gcloud auth login` and `gcloud auth application-default login` yourself. Do not copy tokens or the ADC JSON file into the repository. Terraform reads ADC automatically. If the agent's isolated environment does not resolve the same user profile, pass `GOOGLE_APPLICATION_CREDENTIALS` as the existing ADC **file path** in that process; never put its contents into settings or code.

Copy `terraform.tfvars.example` to `terraform.tfvars` and enter a globally unique project ID, the existing billing account ID and your chosen email. The budget currency must match the actual billing account currency. If it is TRY, use a small TRY-denominated alert amount instead of a USD amount. Credits are excluded from the underlying cost measure, so alerts can occur while a promotional credit keeps the payable bill at zero.

The budget sends email through its dedicated Monitoring channel and disables default billing-role recipients. Thresholds are 80% and 100% actual cost, and 100% forecast. This is an alerts-only budget, not an automatic spending cap.

```powershell
terraform '-chdir=infra/bootstrap/gcp' init '-input=false' '-lockfile=readonly'
terraform '-chdir=infra/bootstrap/gcp' validate
terraform '-chdir=infra/bootstrap/gcp' plan '-input=false' '-out=bootstrap.tfplan'
# Inspect every proposed resource before applying the saved plan.
terraform '-chdir=infra/bootstrap/gcp' apply '-input=false' 'bootstrap.tfplan'
```

The initial state is local only because the private backend does not exist yet. After apply, verify the budget, channel recipient, private bucket and project billing link; then migrate both bootstrap states to different prefixes in this bucket:

```powershell
Copy-Item infra/bootstrap/gcp/backend.tf.example infra/bootstrap/gcp/backend.tf
Copy-Item infra/bootstrap/gcp/backend.hcl.example infra/bootstrap/gcp/backend.hcl
# Edit backend.hcl with the actual bucket name.
terraform '-chdir=infra/bootstrap/gcp' init '-migrate-state' '-backend-config=backend.hcl'

Copy-Item infra/bootstrap/aws/backend.tf.example infra/bootstrap/aws/backend.tf
Copy-Item infra/bootstrap/aws/backend.hcl.example infra/bootstrap/aws/backend.hcl
# Use the same bucket, but prefix luma/bootstrap/aws-budget.
terraform '-chdir=infra/bootstrap/aws' init '-migrate-state' '-backend-config=backend.hcl'
```

Confirm both `state list` outputs and no-change plans after migration. Keep the remote state bucket until all other infrastructure has been destroyed. The project uses `deletion_policy = "PREVENT"` and the state bucket has `prevent_destroy = true`; deliberate final cleanup requires first migrating retained state safely and removing those guards. Never delete the backend before destroying the application stacks.

The bucket keeps its ten most recent noncurrent versions plus the live version; soft deletion is disabled to avoid an additional retention charge. Access is uniform and public access is prohibited. No paid customer-managed KMS key is needed. GitHub federation and explicit state-bucket permissions for CI identities come in the next stack.

After project creation, set it as the CLI/quota project:

```powershell
gcloud config set project YOUR_PROJECT_ID
gcloud auth application-default set-quota-project YOUR_PROJECT_ID
```

On provider updates, lock both supported platforms and commit the lockfile:

```powershell
terraform '-chdir=infra/bootstrap/gcp' providers lock '-platform=windows_amd64' '-platform=linux_amd64'
```
