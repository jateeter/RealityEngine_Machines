# Node release verification receipts

The checksum list and detached signature were retrieved over verified HTTPS from `https://nodejs.org/dist/v26.13.1/SHASUMS256.txt` and its `.sig` companion on 2 December 2026 (client date). They are verification metadata for the existing cached distribution, not executable dependencies. No archive or full license bundle is redistributed here.

The selected archive checksum and installed-file comparisons are recorded in `../../acceptance/ei05-node-distribution.json`. Release-signing authenticity remains NOT_VERIFIED: signature presence is not signature validation. The verifier and tests are in `../../tools/verify_ei05_node_distribution.py` and `../../tools/test_ei05_node_distribution.py`.
