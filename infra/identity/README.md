# Required Microsoft Entra sign-in

This root defines two single-tenant application registrations, their service principals, the API's `Photos.ReadWrite` delegated scope, version-2 access tokens and the SPA's exact redirect URLs. It creates no Azure hosting resource, subscription, password or client secret. The browser uses authorization code with PKCE through MSAL. The Google API verifies the resulting Entra access token.

The production callback is the AWS origin with a trailing `/`, matching the frontend's MSAL configuration. The local Entra callback is `http://localhost:5173/`. CORS continues to use the origin without a trailing slash.

An existing university/work directory is usable only if its administrators permit these registrations and consent. A portal 401 alone does not establish whether registration is allowed: Entra admin-center access and application-creation permission are separate settings. Check the signed-in user's actual directory access without modifying tenant-wide settings. If creation is denied, ask the instructor/IT for the Application Developer role or ownership of appropriately provisioned registrations; do not attempt to bypass directory restrictions.

1. Install the official Azure CLI and run `./scripts/connect-entra.ps1` from the repository root (or `az login --allow-no-subscriptions`). If several directories are available, select the intended one and verify its tenant ID. A paid Azure hosting subscription is not required by this Terraform root.
2. Authenticate Google ADC separately for the existing private state backend. Copy the backend/variable examples to ignored real files. Enter the actual tenant ID, private state bucket and deployed AWS origin.
3. Initialize: `terraform init -backend-config=backend.hcl -lockfile=readonly`.
4. Review `terraform plan -out=identity.tfplan`, then apply that saved plan. The application owner is the signed-in identity. No university tenant-wide policy, user, group or unrelated registration is managed.
5. Leave `pre_authorize_spa = false` unless an authorized administrator permits API pre-authorization. The ordinary user-consent flow can be used where policy allows it. If tenant policy requires administrator consent, the administrator must grant it; record that actual manual step in README.
6. Copy the three public outputs to GitHub repository variables `ENTRA_TENANT_ID`, `ENTRA_API_CLIENT_ID`, and `ENTRA_SPA_CLIENT_ID`. These are identifiers, not secrets. On the next main deployment the pipeline builds the API, applies `infra/gcp/api`, then rebuilds the frontend using its actual API URL.
7. Verify browser sign-in, a real photo upload/thumbnail, persistence and unauthenticated API rejection. A successful Terraform plan does not prove the directory permits application creation or that consent/sign-in works.

Identity registrations are a separate bootstrap state managed by the directory-authorized operator. AWS/Google application deployments use GitHub OIDC. CI statically validates this root but receives no Microsoft Graph directory-write identity. If identity permissions must be changed, rerun this root using authorized directory credentials and document any administrator grants. Do not create a Graph client secret to simplify automation.

Destroy these registrations deliberately after the recording and after disabling the signed-in app. Retain the GCS backend until all other stacks are removed.

References: [app registrations](https://learn.microsoft.com/en-us/entra/identity-platform/quickstart-register-app), [default user permissions](https://learn.microsoft.com/en-us/entra/fundamentals/users-default-permissions), [Application Developer role](https://learn.microsoft.com/en-us/entra/identity/role-based-access-control/permissions-reference#application-developer), [Terraform provider](https://registry.terraform.io/providers/hashicorp/azuread/latest/docs).
