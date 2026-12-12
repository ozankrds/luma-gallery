# AWS frontend

This stack defines a private encrypted S3 frontend bucket with public-access blocking, ownership enforcement, versioning and old-version cleanup. An HTTPS Lambda function URL serves the build using an execution role that can only read that bucket and write its own seven-day logs. Lambda scales to zero and needs no stored credentials, VM, NAT gateway or paid domain.

CloudFront creation was attempted on 2026-12-12 and AWS rejected it with `Your account must be verified before you can add new CloudFront resources`. The Lambda URL is the deadline-compatible hosting path. `enable_cloudfront = false` is the default; optional CloudFront/OAC/cache/security-header configuration remains in Terraform for switching after account verification. The created OAC and policies have no running distribution. This is a real HTTPS frontend host, not a local development server.

All visitor photo data and Terraform state belong in separate Google Cloud buckets. This S3 bucket contains only reproducible frontend build files, and `force_destroy = true` allows Terraform to clean them up during the assignment's final destroy. Never copy uploaded photos, state or secrets into this bucket.

Prerequisites: verified AWS/Google budgets and the private shared GCS backend. Set the public inputs from `terraform.tfvars.example`, copy `backend.hcl.example` to ignored `backend.hcl`, then initialize, review and apply a saved plan. The GCS backend needs Google credentials even though this stack creates AWS resources. GitHub will get AWS and Google credentials through OIDC, configured in the identity bootstrap milestone.

```powershell
terraform '-chdir=infra/aws' init '-backend-config=backend.hcl'
terraform '-chdir=infra/aws' plan '-out=frontend.tfplan'
terraform '-chdir=infra/aws' apply 'frontend.tfplan'
```

The endpoint initially has no website files. Build React with its real public Entra/API/GA4 configuration, then upload `frontend/dist/` through the deployment workflow. Hashed assets use immutable caching and `index.html` uses revalidation. When CloudFront is enabled, invalidate `/` and `/index.html`. Missing assets remain errors; there is no blanket error-to-index rewrite.

The account currently has a 10-execution Lambda concurrency limit. AWS requires a minimum 10-execution unreserved pool, so this function cannot reserve a smaller concurrency limit. At 128 MiB and a five-second timeout, small assignment traffic should remain inexpensive, but budgets are alerts rather than hard spending caps. Check the actual endpoint, asset responses, security headers and private S3 denial after deployment.

On provider updates, generate signed hashes for both Windows AMD64 and Linux AMD64 with `terraform providers lock -platform=windows_amd64 -platform=linux_amd64` and commit the lockfile.

The Lambda ZIP explicitly uses file mode `0644` so Windows and Linux do not produce different package checksums solely because of file permissions. Application deployment remains in GitHub Actions; local bootstrap plans should agree with its package hash.
