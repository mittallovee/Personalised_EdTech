"""K-12: a flag named in the server's settings must reach the API container.

Found on the first deploy of the quick test builder: ``FEATURE_FLAGS`` in ``/etc/qbank/settings``
was read by ``deploy.sh`` and then dropped, so no feature could be switched on in production.
"""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]


def test_the_api_service_receives_the_feature_flags() -> None:
    compose = yaml.safe_load((ROOT / "compose.yaml").read_text(encoding="utf-8"))
    environment = compose["services"]["api"]["environment"]
    assert environment["FEATURE_FLAGS"] == "${FEATURE_FLAGS:-}"  # empty: everything stays off


def test_the_deploy_script_writes_the_servers_flags_to_the_env_file() -> None:
    script = (ROOT / "infra/aws/deploy.sh").read_text(encoding="utf-8")
    env_file = script.split("<<ENV\n", 1)[1].split("\nENV\n", 1)[0]
    # ``:-`` because the script runs with ``set -u`` and most servers have no flags.
    assert "FEATURE_FLAGS=${FEATURE_FLAGS:-}" in env_file.splitlines()
