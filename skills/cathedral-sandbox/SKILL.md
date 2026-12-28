---
name: cathedral-sandbox
description: Create, run commands in, transfer files to and from, pause/resume, snapshot, fork from snapshots, and delete Cathedral confidential Linux sandboxes on AMD SEV-SNP ($0.01/hr for 2 vCPU / 4 GiB). Use when executing untrusted code, running tests, or fanning out parallel jobs with offline-verifiable receipts.
---

# Cathedral Confidential Sandboxes

Run isolated Linux sandboxes on AMD SEV-SNP hardware at $0.0025 per GiB-hour flat ($0.01/hr for `sealed-2x4`, 50 GiB disk included, billed by the second). Every create, command, and file transfer leaves receipts verifiable offline.

`ctcli 0.7.0` installs both `cathedral` and `ctcli` pointing to the same CLI entrypoint; every command below works identically under either name.

## When to use

- Execute untrusted code, builds, tests, or agent tool runs inside AMD SEV-SNP encrypted RAM.
- Fan out parallel evals or RL rollouts via `POST /v1/sandboxes/batch` (1 to 1,000) or take a disk snapshot and fork new sandboxes from it (running processes and RAM are not kept in disk snapshots).
- Pause/resume running rooms (`POST /v1/sandboxes/{id}/pause` and `.../resume`; paused rooms remain billed until deleted or expired). Note that `sleep`, `wake`, and direct `fork` endpoints are not yet open to customers (`404 sandbox_not_found`), and `auto_sleep_seconds` currently returns `422` while disabled.
- Enforce strict egress with `--network deny_all` or `--network allowlist --egress-allow <host>`.

## Quick workflow

```sh
# Install CLI and authenticate (pause for user browser approval)
curl -fsSL https://cathedral.computer/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
cathedral --json login --budget 25 --days 30

# Create a confidential sandbox (bounded lifetime up to 86400s; paid accounts can omit lifetime_seconds or set keep_alive: true via HTTPS)
cathedral --json sandbox create --template sealed-2x4 --lifetime 1800 --label job=myjob --wait > sbx.json
SBX=$(python3 -c 'import json; print(json.load(open("sbx.json"))["id"])')

# Upload files, run encrypted foreground commands (argv form, <=45s), download outputs
cathedral sandbox upload "$SBX" ./job.py /work/job.py
cathedral sandbox exec "$SBX" -- python3 /work/job.py
cathedral sandbox download "$SBX" /work/out.txt -o out.txt

# Always delete when done and report spend
cathedral sandbox delete "$SBX" --yes
cathedral sandbox usage --group-by job --label job=myjob
```

## Rules

- Always check `hardware == "amd_sev_snp"` before running sensitive work.
- Label every sandbox (`--label job=<job>`) and delete all sandboxes and snapshots when finished.
- Never print, log, or embed API keys in URLs, labels, or command arguments.
- Send argv lists to `exec` so offline receipt verification can match every command cleanly.
- Do not bypass encrypted foreground exec defaults for confidential work.
- If the API answers 402 `insufficient_credits`, stop and ask your user to add prepaid credit at https://cathedral.computer/console/?view=billing. An agent cannot pay.

## Reference

- Executable onboarding: https://cathedral.computer/get-started.md
- Full agent guide: https://cathedral.computer/llms.txt
- OpenAPI spec: https://cathedral.computer/openapi.json
- Trust boundary: https://cathedral.computer/docs/sandboxes/what-cathedral-can-see/
