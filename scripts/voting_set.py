#!/usr/bin/env python3
"""The voting set: the runtimes every quorum in this repository is held over.

RealityEngine_CI/docs/QUORUM_CONTRACT.md section 1. Quorum is N-of-N over these
runtimes, never a majority: 5-of-5 since 2026-12-09, when the owner promoted
Rust and Go from conformance followers to voters (RealityEngine_CI#839).

This is a copy of RealityEngine_CI/scripts/lib/voting_set.py, the authority;
RealityEngine_CI scripts/tests/test-voting-set.sh fails when the two differ.
tests/support/voting-set.ts is the TypeScript form, held equal by
tests/contracts/voting_set_test.py.
"""
from __future__ import annotations

VOTING_RUNTIMES: tuple[str, ...] = ("cpp", "lsp", "scala", "rust", "go")
DEFAULT_ENGINE_SPEC = ",".join(f"{r}:1" for r in VOTING_RUNTIMES)
QUORUM_NAME = f"{len(VOTING_RUNTIMES)}-of-{len(VOTING_RUNTIMES)}"


def is_voting_runtime(runtime: str) -> bool:
    return runtime in VOTING_RUNTIMES
