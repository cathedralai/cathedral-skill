---
name: cathedral-verify
description: Verify Cathedral confidential sandbox evidence offline against AMD's ARK, ASK, and VCEK certificate chain, approved guest measurements, minimum TCB floor, and Ed25519 receipt chains. Use before claiming any sandbox result is hardware-attested.
---

# Cathedral Offline Attestation Verification

Never claim a sandbox run is attested until offline verification prints `PASS` (exit code `0`). Verification checks the AMD SEV-SNP report, AMD certificate chain (ARK, ASK, VCEK), debug-off policy, approved measurement list, minimum TCB floor, and every guest and platform receipt signature locally without trusting Cathedral at verification time.

## When to use

- After running sensitive code, evals, RL rollouts, or CI jobs in a Cathedral sandbox.
- Before publishing an attested result or handing a proof artifact to an auditor.

## Workflow

Both `cathedral` and `ctcli` (`0.7.0`) invoke the same CLI (`receipt verify`):

```sh
# 1. Download sandbox evidence
cathedral sandbox evidence "$SBX" -o evidence.json

# 2. Fetch trust roots (pin these via an independent channel for high-assurance workflows)
curl -fsSL https://cathedral.computer/customer-receipt-trusted-keys.json -o customer-receipt-trusted-keys.json
curl -fsSL https://cathedral.computer/approved-measurements.json -o approved-measurements.json

# 3. Verify offline with hotel-aware approved list and Genoa TCB floor
cathedral receipt verify \
  --bundle evidence.json \
  --trusted-keys-file customer-receipt-trusted-keys.json \
  --approved-list approved-measurements.json \
  --min-tcb genoa:bl=12,tee=0,snp=30,ucode=88
```

## Interpreting exit codes

- `0` (`PASS`): SEV-SNP report and AMD ARK/ASK/VCEK chain verified with debug off, measurement is approved for the named hotel, TCB floor met, all guest and platform receipts verified, and argv commands matched.
- `1` (`FAIL`): Verification failed. Report the exact failing check line; never describe the run as verified.
- `3` (`NOT PROVEN`): Evidence is incomplete (for example, shell-string commands instead of argv lists, or `--skip-amd`). Report as not proven.

## Reference

- Offline verification docs: https://cathedral.computer/docs/receipts/verify.md
- Zero-trust browser verifier: https://cathedral.computer/verify/
- Signed approved measurements: https://cathedral.computer/approved-measurements.signed.json
- Published signing keys: https://cathedral.computer/signing-keys.json
- What Cathedral can still see: https://cathedral.computer/docs/sandboxes/what-cathedral-can-see.md
