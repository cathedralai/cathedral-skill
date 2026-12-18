---
name: cathedral-sandbox
description: Create, run commands in, transfer files to and from, snapshot, fork, and delete Cathedral confidential Linux sandboxes on AMD SEV-SNP ($0.01/hr for 2 vCPU / 4 GiB). Use when executing untrusted code, running tests, or fanning out parallel jobs with offline-verifiable receipts.
---

# Cathedral Confidential Sandboxes

Run isolated Linux sandboxes on AMD SEV-SNP hardware at $0.0025 per GiB-hour flat ($0.01/hr for `sealed-2x4`, 50 GiB free disk, billed by the second). Every create, command, and file transfer leaves receipts verifiable offline.

Canonical CLI is `cathedral` (backward-compatible alias `ctcli` 0.6.6 installed by the current scripts).

## When to use

- Execute untrusted code, builds, tests, or agent tool runs inside AMD SEV-SNP encrypted RAM.
- Fan out parallel evals or RL rollouts via `POST /v1/sandboxes/batch` (1 to 1,000) or snapshot and fork state.
- Enforce strict egress with `--network deny_all` or `--network allowlist --egress-allow <host>`.

## Quick workflow

```sh
# Install CLI and authenticate (pause for user browser approval)
curl -fsSL https://cathedral.computer/install.sh | sh
ctcli --json login --budget 25 --days 30

# Create a confidential sandbox
ctcli --json sandbox create --template sealed-2x4 --lifetime 1800 --label job=myjob --wait > sbx.json
SBX=$(python3 -c 'import json; print(json.load(open("sbx.json"))["id"])')

# Upload files, run encrypted foreground commands (argv form), download outputs
ctcli sandbox upload "$SBX" ./job.py /work/job.py
ctcli sandbox exec "$SBX" -- python3 /work/job.py
ctcli sandbox download "$SBX" /work/out.txt -o out.txt

# Always delete when done and report spend
ctcli sandbox delete "$SBX" --yes
ctcli sandbox usage --group-by job --label job=myjob
```

## Rules

- Always check `hardware == "amd_sev_snp"` before running sensitive work.
- Label every sandbox (`--label job=<job>`) and delete all sandboxes and snapshots when finished.
- Never print, log, or embed API keys in URLs, labels, or command arguments.
- Send argv lists to `exec` so offline receipt verification can match every command cleanly.
- Do not bypass encrypted foreground exec defaults for confidential work.

## Reference

- Executable onboarding: https://cathedral.computer/get-started.md
- Full HTTPS contract: https://cathedral.computer/docs/api-contract.md
- Routing index: https://cathedral.computer/llms.txt
- Report friction (zero auth): https://cathedral.computer/feedback.md
