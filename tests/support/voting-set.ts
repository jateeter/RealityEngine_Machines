/**
 * The voting set (RealityEngine_CI/docs/QUORUM_CONTRACT.md section 1): every
 * quorum spec is held over these runtimes, N-of-N, never a majority. 5-of-5
 * since 2026-12-09, when Rust and Go became voters (RealityEngine_CI#839).
 *
 * The same list as scripts/voting_set.py (tests/contracts/voting_set_test.py
 * holds them equal), which copies RealityEngine_CI/scripts/lib/voting_set.py.
 * Import it; never write the list out in a spec.
 */
export const VOTERS = ['cpp', 'lsp', 'scala', 'rust', 'go'] as const;
export type Voter = (typeof VOTERS)[number];
export const QUORUM_NAME = `${VOTERS.length}-of-${VOTERS.length}`;
