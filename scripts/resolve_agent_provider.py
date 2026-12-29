#!/usr/bin/env python3
"""AAuth agent identifier validation and Agent Provider directory resolution.

Implements AAUTH-09 (RealityEngine_Machines#597):
- Validates AAuth Protocol 1.0 draft 00 (§5.2 / §11.1.1) agent identifiers
  (`aauth:<local>@<domain>`, optional `+<discriminator>` for depth-1 clone
  sub-agents) matching the AAUTH-03 community conformance vectors.
- Resolves a machine's `metadata.agentBinding` through `RE_A2A_DIRECTORY_PATH`
  (`config/integrations.json` across `a2a.agents`, `a2aAgents`, and
  `integrations[]`) to the governing Agent Provider issuer, discovery URL,
  and JWKS URI without embedding static credentials in machine metadata.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit

MAX_AGENT_LOCAL_LENGTH = 255
MAX_AGENT_DOMAIN_LENGTH = 253

_LABEL_RE = r"[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
_DOMAIN_RE = re.compile(rf"^{_LABEL_RE}(?:\.{_LABEL_RE})*$")
_LOCAL_RE = re.compile(r"^[A-Za-z0-9._-]+(?:\+[A-Za-z0-9._-]+)?$")

_FORBIDDEN_CREDENTIAL_KEYS = frozenset(
    {
        "bearerToken",
        "bearer_token",
        "clientSecret",
        "client_secret",
        "privateKey",
        "private_key",
        "apiKey",
        "api_key",
        "accessToken",
        "access_token",
    }
)


class AgentProviderResolutionError(ValueError):
    """Fail-closed error raised when an agent binding cannot resolve an Agent Provider."""


def parse_aauth_agent_id(value: Any) -> dict[str, Any] | None:
    """Parse an AAuth draft 00 agent identifier (`aauth:<local>@<domain>`).

    Returns a structured dict on success or `None` when invalid.
    """
    if not isinstance(value, str) or not value.startswith("aauth:"):
        return None
    rest = value[len("aauth:") :]
    at = rest.rfind("@")
    if at <= 0 or at == len(rest) - 1:
        return None
    local = rest[:at]
    domain = rest[at + 1 :]
    if len(local) > MAX_AGENT_LOCAL_LENGTH or len(domain) > MAX_AGENT_DOMAIN_LENGTH:
        return None
    if not _LOCAL_RE.match(local) or not _DOMAIN_RE.match(domain):
        return None
    if "+" in local:
        name, discriminator = local.split("+", 1)
    else:
        name, discriminator = local, None
    return {
        "identifier": value,
        "local": local,
        "name": name,
        "discriminator": discriminator,
        "domain": domain,
    }


def is_valid_aauth_agent_id(value: Any) -> bool:
    """Return True iff `value` is a valid AAuth draft 00 agent identifier."""
    return parse_aauth_agent_id(value) is not None


def _reject_embedded_credentials(obj: Any, context: str) -> None:
    if not isinstance(obj, dict):
        return
    is_jwk = "kty" in obj
    for key, val in obj.items():
        if (key in _FORBIDDEN_CREDENTIAL_KEYS or (is_jwk and key == "d")) and val not in (None, ""):
            raise AgentProviderResolutionError(
                f"{context} must not embed static credential field {key!r}"
            )
        if isinstance(val, dict):
            _reject_embedded_credentials(val, f"{context}.{key}")


def _validate_https_url(value: Any, label: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise AgentProviderResolutionError(f"{label} must be a non-empty HTTPS URL")
    raw = value.strip()
    parts = urlsplit(raw)
    if parts.scheme != "https" or not parts.netloc:
        raise AgentProviderResolutionError(f"{label} must use https scheme with a host: {raw!r}")
    if parts.query or parts.fragment:
        raise AgentProviderResolutionError(f"{label} must not include query or fragment: {raw!r}")
    if parts.username or parts.password:
        raise AgentProviderResolutionError(f"{label} must not embed URL credentials")
    path = parts.path.rstrip("/")
    return f"https://{parts.netloc}{path}"


def load_directory_agents(directory_doc: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Extract normalized A2A/AAuth directory entries across all three directory shapes.

    Precedence matches the five voting engines and Manager PE (`RE_A2A_DIRECTORY_PATH`):
      1. `a2a.agents` (object map)
      2. `a2aAgents` (object map or list)
      3. `integrations[]` (entries with `type`/`protocol == 'a2a'` or nested `a2a` object)
    """
    if not isinstance(directory_doc, dict):
        raise AgentProviderResolutionError("agent directory document must be a JSON object")

    agents: dict[str, dict[str, Any]] = {}

    a2a_section = directory_doc.get("a2a")
    if isinstance(a2a_section, dict) and isinstance(a2a_section.get("agents"), dict):
        for key, entry in a2a_section["agents"].items():
            if isinstance(key, str) and key and isinstance(entry, dict):
                agents[key] = dict(entry)

    raw_a2a_agents = directory_doc.get("a2aAgents")
    if isinstance(raw_a2a_agents, dict):
        for key, entry in raw_a2a_agents.items():
            if isinstance(key, str) and key and isinstance(entry, dict) and key not in agents:
                agents[key] = dict(entry)
    elif isinstance(raw_a2a_agents, list):
        for entry in raw_a2a_agents:
            if not isinstance(entry, dict):
                continue
            key = str(entry.get("agentId") or entry.get("id") or entry.get("name") or "")
            if key and key not in agents:
                agents[key] = dict(entry)

    integrations = directory_doc.get("integrations")
    if isinstance(integrations, list):
        for item in integrations:
            if not isinstance(item, dict):
                continue
            typ = item.get("type") if isinstance(item.get("type"), str) else ""
            proto = item.get("protocol") if isinstance(item.get("protocol"), str) else ""
            nested = item.get("a2a") if isinstance(item.get("a2a"), dict) else None
            key = str(
                item.get("a2aAgentId")
                or item.get("agentId")
                or item.get("id")
                or item.get("name")
                or ""
            )
            if key and (typ == "a2a" or proto == "a2a" or nested is not None):
                if key not in agents:
                    merged = dict(nested) if nested is not None else dict(item)
                    if nested is not None:
                        for extra_key in ("aauth", "aauthAgent", "agentProvider", "aauthProvider"):
                            if extra_key in item and extra_key not in merged:
                                merged[extra_key] = item[extra_key]
                    agents[key] = merged

    return agents


def _extract_entry_aauth_agent(entry: dict[str, Any]) -> str | None:
    direct = entry.get("aauthAgent")
    if isinstance(direct, str) and direct.strip():
        return direct.strip()
    aauth_block = entry.get("aauth")
    if isinstance(aauth_block, dict):
        for field in ("agent", "aauthAgent", "sub"):
            val = aauth_block.get(field)
            if isinstance(val, str) and val.strip():
                return val.strip()
    return None


def _extract_provider_spec(entry: dict[str, Any], directory_doc: dict[str, Any], domain: str) -> Any:
    for field in ("agentProvider", "aauthProvider"):
        if field in entry and entry[field] is not None:
            return entry[field]
    aauth_block = entry.get("aauth")
    if isinstance(aauth_block, dict):
        for field in ("provider", "agentProvider", "issuer", "providerIssuer"):
            if field in aauth_block and aauth_block[field] is not None:
                if field in ("issuer", "providerIssuer"):
                    return {
                        "issuer": aauth_block[field],
                        "discoveryUrl": aauth_block.get("discoveryUrl"),
                        "jwksUri": aauth_block.get("jwksUri") or aauth_block.get("jwks_uri"),
                    }
                return aauth_block[field]

    for section_path in (("aauth", "providers"), ("a2a", "aauthProviders")):
        cur: Any = directory_doc
        for part in section_path:
            cur = cur.get(part) if isinstance(cur, dict) else None
        if isinstance(cur, dict) and domain in cur and cur[domain] is not None:
            return cur[domain]

    return None


def resolve_agent_provider(
    binding: dict[str, Any],
    directory_doc: dict[str, Any],
) -> dict[str, Any]:
    """Resolve an `agentBinding` against an agent directory to its Agent Provider.

    Fails closed (`AgentProviderResolutionError`) on missing directory entries,
    invalid or conflicting AAuth agent identifiers, missing/non-HTTPS Agent
    Provider issuers, or embedded static credentials.
    """
    if not isinstance(binding, dict):
        raise AgentProviderResolutionError("agentBinding must be an object")
    _reject_embedded_credentials(binding, "agentBinding")

    agent_id = binding.get("agent")
    if not isinstance(agent_id, str) or not agent_id.strip():
        raise AgentProviderResolutionError("agentBinding.agent must be a non-empty string")
    agent_id = agent_id.strip()

    binding_aauth = binding.get("aauthAgent")
    if binding_aauth is not None:
        if not is_valid_aauth_agent_id(binding_aauth):
            raise AgentProviderResolutionError(
                f"agentBinding.aauthAgent is not a valid AAuth identifier: {binding_aauth!r}"
            )

    explicit_key = binding.get("agentDirectoryEntry")
    if explicit_key is not None and (not isinstance(explicit_key, str) or not explicit_key.strip()):
        raise AgentProviderResolutionError(
            "agentBinding.agentDirectoryEntry must be a non-empty string when present"
        )

    directory_agents = load_directory_agents(directory_doc)

    matched_key: str | None = None
    entry: dict[str, Any] | None = None
    if explicit_key is not None:
        key = explicit_key.strip()
        if key not in directory_agents:
            raise AgentProviderResolutionError(
                f"agentDirectoryEntry {key!r} not found in agent directory"
            )
        matched_key = key
        entry = directory_agents[key]
    elif agent_id in directory_agents:
        matched_key = agent_id
        entry = directory_agents[agent_id]
    elif binding_aauth is not None:
        matches = [
            (k, v)
            for k, v in directory_agents.items()
            if _extract_entry_aauth_agent(v) == binding_aauth
        ]
        if len(matches) == 1:
            matched_key, entry = matches[0]
        elif len(matches) > 1:
            raise AgentProviderResolutionError(
                f"multiple directory entries match aauthAgent {binding_aauth!r}: "
                + ", ".join(k for k, _ in matches)
            )

    if entry is None or matched_key is None:
        raise AgentProviderResolutionError(
            f"agent {agent_id!r} could not be resolved in the agent directory"
        )

    _reject_embedded_credentials(entry, f"directory[{matched_key!r}]")

    entry_aauth = _extract_entry_aauth_agent(entry)
    if entry_aauth is not None and not is_valid_aauth_agent_id(entry_aauth):
        raise AgentProviderResolutionError(
            f"directory entry {matched_key!r} carries invalid aauthAgent: {entry_aauth!r}"
        )
    if binding_aauth is not None and entry_aauth is not None and binding_aauth != entry_aauth:
        raise AgentProviderResolutionError(
            f"conflicting aauthAgent for {matched_key!r}: "
            f"binding has {binding_aauth!r}, directory has {entry_aauth!r}"
        )

    resolved_aauth = binding_aauth or entry_aauth
    if resolved_aauth is None:
        raise AgentProviderResolutionError(
            f"no AAuth agent identifier declared on agentBinding or directory entry {matched_key!r}"
        )

    parsed = parse_aauth_agent_id(resolved_aauth)
    assert parsed is not None  # validated above

    provider_spec = _extract_provider_spec(entry, directory_doc, parsed["domain"])
    if provider_spec is None:
        raise AgentProviderResolutionError(
            f"no Agent Provider configured in directory for {resolved_aauth!r} "
            f"(domain {parsed['domain']!r})"
        )

    # Per AAuth Protocol 1.0 draft 00, jwks_uri is discovered by fetching
    # discoveryUrl (`/.well-known/aauth-agent.json`) and reading its `jwks_uri`
    # member; do not synthesize a guessed well-known JWKS path when omitted.
    if isinstance(provider_spec, str):
        issuer = _validate_https_url(provider_spec, "agentProvider issuer")
        discovery_url = f"{issuer}/.well-known/aauth-agent.json"
        jwks_uri = None
    elif isinstance(provider_spec, dict):
        _reject_embedded_credentials(provider_spec, f"directory[{matched_key!r}].agentProvider")
        issuer_raw = provider_spec.get("issuer") or provider_spec.get("providerIssuer")
        issuer = _validate_https_url(issuer_raw, "agentProvider.issuer")
        raw_discovery = provider_spec.get("discoveryUrl") or provider_spec.get("discovery_url")
        raw_jwks = provider_spec.get("jwksUri") or provider_spec.get("jwks_uri")
        discovery_url = (
            _validate_https_url(raw_discovery, "agentProvider.discoveryUrl")
            if raw_discovery is not None
            else f"{issuer}/.well-known/aauth-agent.json"
        )
        jwks_uri = (
            _validate_https_url(raw_jwks, "agentProvider.jwksUri")
            if raw_jwks is not None
            else None
        )
    else:
        raise AgentProviderResolutionError("agentProvider entry must be a string URL or object")

    card_url_raw = entry.get("agentCardUrl") or entry.get("url")
    agent_card_url = (
        _validate_https_url(card_url_raw, "directory agentCardUrl")
        if card_url_raw is not None
        else None
    )

    return {
        "agent": agent_id,
        "directoryKey": matched_key,
        "aauthAgent": resolved_aauth,
        "agentLocal": parsed["local"],
        "agentDomain": parsed["domain"],
        "isSubAgent": parsed["discriminator"] is not None,
        "agentProviderIssuer": issuer,
        "discoveryUrl": discovery_url,
        "jwksUri": jwks_uri,
        "agentCardUrl": agent_card_url,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Resolve a machine's metadata.agentBinding to its AAuth Agent Provider via RE_A2A_DIRECTORY_PATH."
    )
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--machine", type=Path, help="Path to a machine JSON file")
    source.add_argument("--binding", type=Path, help="Path to a standalone agentBinding JSON file")
    parser.add_argument(
        "--directory",
        type=Path,
        required=True,
        help="Path to the RE_A2A_DIRECTORY_PATH JSON document (e.g. config/integrations.json)",
    )
    args = parser.parse_args(argv)

    try:
        directory_doc = json.loads(args.directory.read_text(encoding="utf-8"))
        if args.machine is not None:
            machine_doc = json.loads(args.machine.read_text(encoding="utf-8"))
            binding = machine_doc.get("machine", {}).get("metadata", {}).get("agentBinding")
        else:
            binding = json.loads(args.binding.read_text(encoding="utf-8"))
        resolved = resolve_agent_provider(binding, directory_doc)
    except (OSError, json.JSONDecodeError, AgentProviderResolutionError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(json.dumps(resolved, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
