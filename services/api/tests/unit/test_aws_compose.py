"""M7 7c: the AWS compose override must not loosen the document sandbox (ADR-0024, ADR-0025, K-17).

On the AWS server the database and files are outside the sandbox's internal network, so a small
"gate" container forwards exactly two things to it. These tests read ``compose.aws.yaml`` and fail
if the sandbox gains a network, a published port, more privileges, or a gate that can reach more
than the database and this bucket.
"""

from pathlib import Path
from typing import Any

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[4]
OVERRIDE = ROOT / "compose.aws.yaml"


class Reset:
    """Compose's ``!reset`` / ``!override`` tags: the value replaces the base file's."""

    def __init__(self, value: Any) -> None:
        self.value = value


def _loader() -> type[yaml.SafeLoader]:
    class Loader(yaml.SafeLoader):
        pass

    def tagged(loader: yaml.SafeLoader, node: yaml.Node) -> Reset:
        if isinstance(node, yaml.MappingNode):
            return Reset(loader.construct_mapping(node, deep=True))
        if isinstance(node, yaml.SequenceNode):
            return Reset(loader.construct_sequence(node, deep=True))
        return Reset(loader.construct_scalar(node))  # type: ignore[arg-type]

    Loader.add_constructor("!reset", tagged)
    Loader.add_constructor("!override", tagged)
    return Loader


@pytest.fixture(scope="module")
def override() -> dict[str, Any]:
    document: dict[str, Any] = yaml.load(OVERRIDE.read_text(encoding="utf-8"), Loader=_loader())  # noqa: S506
    return document["services"]


def test_the_sandbox_gains_no_network_port_privilege_or_mount(override: dict[str, Any]) -> None:
    sandbox = override["ingest-worker"]
    # Anything not named here is inherited from compose.yaml: the internal-only network, the
    # read-only filesystem, no capabilities, the limits. Naming one of these would change it.
    for loosened in (
        "networks",
        "network_mode",
        "ports",
        "extra_hosts",
        "privileged",
        "cap_add",
        "read_only",
        "cap_drop",
        "security_opt",
        "mem_limit",
        "cpus",
        "pids_limit",
        "devices",
        "pid",
        "dns",
    ):
        assert loosened not in sandbox, f"the AWS override changes the sandbox's {loosened}"
    for mount in (sandbox.get("volumes") or Reset([])).value:
        raise AssertionError(f"the sandbox must mount nothing, got {mount}")


def test_the_sandbox_reaches_the_world_only_through_the_gate(override: dict[str, Any]) -> None:
    environment = override["ingest-worker"]["environment"]
    assert environment["HTTPS_PROXY"] == "http://gate:8888"
    assert "AWS_ACCESS_KEY_ID" in environment and "AWS_SECRET_ACCESS_KEY" in environment


def test_the_gate_is_the_only_thing_on_both_networks_and_is_locked_down(
    override: dict[str, Any],
) -> None:
    gate = override["postgres"]
    assert gate["networks"].value == {"default": {}, "ingest": {"aliases": ["gate"]}}
    assert gate["read_only"] is True and gate["cap_drop"] == ["ALL"]
    assert "no-new-privileges:true" in gate["security_opt"]
    assert gate["ports"].value == [] and gate["volumes"].value == []
    assert gate["build"]["dockerfile"] == "infra/docker/gate.Dockerfile"


def test_the_gate_forwards_only_this_buckets_s3_addresses(override: dict[str, Any]) -> None:
    hosts = override["postgres"]["environment"].value["S3_HOSTS"].split()
    assert hosts == [
        "${STORAGE_S3_BUCKET:?}.s3.${STORAGE_S3_REGION:?}.amazonaws.com",
        "s3.${STORAGE_S3_REGION}.amazonaws.com",
    ]
    assert not any("*" in host for host in hosts)


def test_only_the_https_proxy_publishes_ports(override: dict[str, Any]) -> None:
    for name, service in override.items():
        ports = service.get("ports")
        if name == "proxy":
            assert ports == ["80:80", "443:443"]
        elif ports is not None:
            assert isinstance(ports, Reset) and ports.value == [], f"{name} publishes ports"


def test_the_gate_script_allows_only_exact_host_names() -> None:
    script = (ROOT / "infra/docker/gate-entrypoint.sh").read_text(encoding="utf-8")
    assert "FilterDefaultDeny Yes" in script and "ConnectPort 443" in script
    assert "^%s$" in script  # anchored, so a look-alike host cannot match


@pytest.mark.parametrize("name", ["postgres", "api", "worker", "web", "proxy"])
def test_every_long_running_service_restarts_by_itself(override: dict[str, Any], name: str) -> None:
    """The server is stopped at night (ADR-0025): after it starts, nobody starts things by hand."""
    assert override[name]["restart"] == "unless-stopped"


def test_the_gate_has_scratch_space_for_its_config_and_a_check_that_needs_no_extra_tool(
    override: dict[str, Any],
) -> None:
    """Found on the first real deploy: a read-only gate that writes to /tmp needs a tmpfs there,
    and its health check must use a tool the image really has (socat), or the stack waits on it."""
    gate = override["postgres"]
    assert any(entry.startswith("/tmp:") for entry in gate["tmpfs"])  # noqa: S108
    check = gate["healthcheck"].value["test"][1]
    assert "socat" in check and "nc " not in check
