import importlib.util
import json
from pathlib import Path

import pytest


@pytest.fixture
def pipeline(monkeypatch):
    path = Path(__file__).resolve().parents[2] / "scripts" / "cloud-ci.py"
    spec = importlib.util.spec_from_file_location("cloud_ci", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    for name, value in {"PROJECT_ID": "luma-test-project", "STATE_BUCKET": "private-state",
                        "FRONTEND_ORIGIN": "https://example.lambda-url.eu-central-1.on.aws",
                        "AWS_ACCOUNT_ID": "123456789012"}.items():
        monkeypatch.setenv(f"LUMA_{name}", value)
    for name in ["TENANT_ID", "API_CLIENT_ID", "SPA_CLIENT_ID"]:
        monkeypatch.delenv(f"LUMA_{name}", raising=False)
    monkeypatch.delenv("GITHUB_STEP_SUMMARY", raising=False)
    return module


def test_pr_plan_never_applies_or_uploads_and_reports_deferred_identity(pipeline, monkeypatch, capsys):
    calls = []
    monkeypatch.setattr(pipeline, "run", lambda *args, **kwargs: calls.append(args))
    pipeline.main("plan")
    assert all(call[0] == "terraform" for call in calls)
    assert not any("apply" in call for call in calls)
    assert {call[1] for call in calls} == {"-chdir=infra/aws", "-chdir=infra/gcp"}
    assert all("-lockfile=readonly" in call for call in calls if "init" in call)
    assert "Entra configuration pending" in capsys.readouterr().out


def test_deployment_uses_built_digest_and_entra_before_publishing_html(pipeline, monkeypatch):
    for name in ["TENANT_ID", "API_CLIENT_ID", "SPA_CLIENT_ID"]:
        monkeypatch.setenv(f"LUMA_{name}", "11111111-1111-1111-1111-111111111111")
    monkeypatch.setenv("GITHUB_SHA", "a" * 40)
    calls = []

    def command(*args, **kwargs):
        calls.append((args, kwargs))
        if args[:3] == ("gcloud", "builds", "submit"):
            return json.dumps({"results": {"images": [{
                "name": "us-central1-docker.pkg.dev/luma-test-project/luma-gallery/api:commit",
                "digest": "sha256:" + "b" * 64}]}})
        if args[:3] == ("terraform", "-chdir=infra/gcp/api", "output"):
            return json.dumps({"api_url": {"value": "https://luma-api.example.run.app"}})

    monkeypatch.setattr(pipeline, "run", command)
    pipeline.main("deploy")
    api_plan = next(args for args, _ in calls if "-chdir=infra/gcp/api" in args and "plan" in args)
    assert any("@sha256:" + "b" * 64 in arg for arg in api_plan)
    build_env = next(kwargs["env"] for args, kwargs in calls if args[:4] == ("npm", "--prefix", "frontend", "run"))
    assert build_env["VITE_AUTH_MODE"] == "entra"
    assert build_env["VITE_API_BASE_URL"] == "https://luma-api.example.run.app"
    assert calls[-1][0][:3] == ("aws", "s3", "cp")  # Publish HTML only after infrastructure/API/assets.
    assert not any("--delete" in args for args, _ in calls)  # Open browsers can still fetch old hashed assets.


def test_ci_cannot_apply_bootstrap_or_unknown_stack(pipeline):
    with pytest.raises(ValueError, match="application stacks"):
        pipeline.terraform("infra/bootstrap/federation", {}, deploy=True)
