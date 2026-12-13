"""OIDC-authenticated application deployment. Bootstrap permissions are managed separately."""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ALLOWED_STACKS = {"infra/aws", "infra/gcp", "infra/gcp/api"}


def run(*args, capture=False, env=None):
    result = subprocess.run(args, cwd=ROOT, check=True, text=True,
                            stdout=subprocess.PIPE if capture else None, env=env)
    return result.stdout.strip() if capture else None


def required(name):
    value = os.environ.get(f"LUMA_{name}", "").strip()
    if not value:
        raise ValueError(f"Missing public repository configuration: LUMA_{name}")
    return value


def summary(message):
    print(message, flush=True)
    if destination := os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(destination, "a", encoding="utf-8") as stream:
            stream.write(message + "\n\n")


def terraform(stack, variables, deploy=False):
    if stack not in ALLOWED_STACKS:
        raise ValueError("CI may only operate application stacks")
    bucket = required("STATE_BUCKET")
    prefix = {"infra/aws": "aws", "infra/gcp": "gcp", "infra/gcp/api": "gcp-api"}[stack]
    run("terraform", f"-chdir={stack}", "init", "-input=false", "-lockfile=readonly",
        f"-backend-config=bucket={bucket}", f"-backend-config=prefix=luma/application/{prefix}")
    arguments = ["terraform", f"-chdir={stack}", "plan", "-input=false", "-no-color", "-lock-timeout=5m"]
    if deploy:
        arguments.append("-out=deploy.tfplan")
    for name, value in variables.items():
        arguments.append(f"-var={name}={value}")
    run(*arguments)
    if deploy:
        run("terraform", f"-chdir={stack}", "apply", "-input=false", "-no-color", "-lock-timeout=5m", "deploy.tfplan")
    summary(f"Terraform {'apply' if deploy else 'plan'} completed: `{stack}`")


def api_variables(project, origin, image):
    return {"project_id": project, "frontend_origin": origin, "image": image,
            "tenant_id": required("TENANT_ID"), "api_client_id": required("API_CLIENT_ID"),
            "spa_client_id": required("SPA_CLIENT_ID")}


def main(mode):
    if mode not in {"plan", "deploy"}:
        raise ValueError("Choose plan or deploy")
    project, origin = required("PROJECT_ID"), required("FRONTEND_ORIGIN")
    if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]", project):
        raise ValueError("Invalid project ID")
    if not re.fullmatch(r"https://[a-zA-Z0-9.-]+", origin):
        raise ValueError("Invalid exact frontend origin")
    deploy = mode == "deploy"
    analytics = os.environ.get("LUMA_GA4_MEASUREMENT_ID", "")
    terraform("infra/aws", {"expected_account_id": required("AWS_ACCOUNT_ID")}, deploy)
    terraform("infra/gcp", {"project_id": project, "frontend_origin": origin,
                            "ga4_measurement_id": analytics}, deploy)
    identity_ready = all(os.environ.get(f"LUMA_{key}") for key in ["TENANT_ID", "API_CLIENT_ID", "SPA_CLIENT_ID"])
    api_url = ""
    if identity_ready:
        if deploy:
            commit = os.environ["GITHUB_SHA"]
            image_tag = f"us-central1-docker.pkg.dev/{project}/luma-gallery/api:{commit}"
            build = json.loads(run("gcloud", "builds", "submit", ".", f"--project={project}",
                "--region=us-central1", "--config=cloudbuild.yaml", "--suppress-logs", "--quiet", "--format=json",
                f"--service-account=projects/{project}/serviceAccounts/luma-build@{project}.iam.gserviceaccount.com",
                f"--gcs-source-staging-dir=gs://{project}-build-source/api", f"--substitutions=_IMAGE={image_tag}", capture=True))
            built = build["results"]["images"][0]
            image = f"{built['name'].split(':')[0]}@{built['digest']}"
        else:
            service = json.loads(run("gcloud", "run", "services", "describe", "luma-api", f"--project={project}",
                                     "--region=us-central1", "--format=json", capture=True))
            image = service["spec"]["template"]["spec"]["containers"][0]["image"]
        terraform("infra/gcp/api", api_variables(project, origin, image), deploy)
        if deploy:
            api_url = json.loads(run("terraform", "-chdir=infra/gcp/api", "output", "-json", capture=True))["api_url"]["value"]
    else:
        summary("Entra configuration pending: API deployment and sign-in are disabled. This is not a complete assignment demo.")
    if deploy:
        frontend_env = {**os.environ, "VITE_AUTH_MODE": "entra", "VITE_API_BASE_URL": api_url,
                        "VITE_ENTRA_TENANT_ID": os.environ.get("LUMA_TENANT_ID", ""),
                        "VITE_ENTRA_API_CLIENT_ID": os.environ.get("LUMA_API_CLIENT_ID", ""),
                        "VITE_ENTRA_SPA_CLIENT_ID": os.environ.get("LUMA_SPA_CLIENT_ID", ""),
                        "VITE_GA4_MEASUREMENT_ID": analytics,
                        "VITE_GA4_DEBUG": os.environ.get("LUMA_GA4_DEBUG") or "false"}
        run("npm", "--prefix", "frontend", "ci")
        run("npm", "--prefix", "frontend", "run", "build", env=frontend_env)
        website_bucket = f"s3://luma-gallery-{required('AWS_ACCOUNT_ID')}-frontend"
        # Retain old hashed assets temporarily: an open browser may still request the previous build.
        run("aws", "s3", "sync", "frontend/dist/", website_bucket, "--exclude", "index.html",
            "--cache-control", "public,max-age=31536000,immutable", "--no-progress")
        run("aws", "s3", "cp", "frontend/dist/index.html", f"{website_bucket}/index.html",
            "--content-type", "text/html", "--cache-control", "no-cache", "--no-progress")
        summary(f"AWS frontend deployed: {origin}")
        if api_url:
            summary(f"Entra-protected Google API deployed: {api_url}")


if __name__ == "__main__":
    main(sys.argv[1])
