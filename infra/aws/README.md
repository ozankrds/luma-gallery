# AWS frontend

This stack defines a private encrypted S3 origin, public-access blocking, bucket-owner-enforced ownership, versioning/old-version cleanup, CloudFront Origin Access Control, an HTTPS CloudFront distribution, caching and browser security headers. It creates no VM, NAT gateway, paid domain or customer-managed KMS key. The default CloudFront hostname/certificate is used.

All visitor photo data and Terraform state belong in separate Google Cloud buckets. This S3 bucket contains only reproducible frontend build files, and `force_destroy = true` allows Terraform to clean them up during the assignment's final destroy. Never copy uploaded photos, state or secrets into this bucket.

Prerequisites: verified AWS/Google budgets and the private shared GCS backend. Set the public inputs from `terraform.tfvars.example`, copy `backend.hcl.example` to ignored `backend.hcl`, then initialize, review and apply a saved plan. The GCS backend needs Google credentials even though this stack creates AWS resources. GitHub will get AWS and Google credentials through OIDC, configured in the identity bootstrap milestone.

```powershell
terraform '-chdir=infra/aws' init '-backend-config=backend.hcl'
terraform '-chdir=infra/aws' plan '-out=frontend.tfplan'
terraform '-chdir=infra/aws' apply 'frontend.tfplan'
```

The distribution initially has no website files. Build React with its real public Entra/API/GA4 configuration, then upload `frontend/dist/` through the deployment workflow. Give hashed assets long-lived immutable cache headers and `index.html` a revalidation policy; invalidate `/` and `/index.html` after each deployment. There is no blanket error-to-index rewrite, since the current app has no path-based router. Missing assets remain errors.

AWS account verification can restrict CloudFront creation even if its read API works; a successful static Terraform validation or plan does not prove deployment works. Read back the distribution status and check the actual HTTPS page and security headers after deployment.

On provider updates, generate signed hashes for both Windows AMD64 and Linux AMD64 with `terraform providers lock -platform=windows_amd64 -platform=linux_amd64` and commit the lockfile.
