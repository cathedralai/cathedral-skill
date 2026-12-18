---
name: cathedral
description: Run code, 60fps computer-use desktops, parallel RL rollouts, CI, and confidential web app previews in Cathedral AMD SEV-SNP sandboxes ($0.01/hr for 2 vCPU / 4 GiB) using the cathedral CLI (or ctcli compatibility alias), with offline cryptographic receipt verification.
---

# Cathedral Confidential Compute (Router Skill)

Cathedral runs isolated Linux sandboxes and 60fps H.264 desktops on AMD SEV-SNP hardware with hardware-encrypted memory at **$0.0025 per GiB-hour flat** ($0.01/hr for `sealed-2x4`, 50 GiB free disk, billed by the second). Every create, command, and file transfer emits receipts you can verify offline against AMD's ARK/ASK/VCEK certificate chain.

Canonical CLI is `cathedral`; `ctcli` (`0.6.6`) is the backward-compatible alias installed by the current scripts.

## Pick the right skill for the task

- **Full reference & CI / Harbor evals:** `skills/cathedral/SKILL.md`
- **Confidential coding sandboxes, files, batch, snapshots & forks:** `skills/cathedral-sandbox/SKILL.md`
- **60fps H.264 + Opus computer-use desktops & Chromium:** `skills/cathedral-computer-use/SKILL.md`
- **Offline AMD SEV-SNP attestation & Ed25519 receipt verification:** `skills/cathedral-verify/SKILL.md`
- **Confidential web app deploys & HTTPS port previews:** `skills/cathedral-deploy/SKILL.md`

## Fast onboarding flow

Read the executable playbook at https://cathedral.computer/get-started.md and execute steps directly, pausing only for user login approval:

```sh
# 1. Install CLI (macOS / Linux; Windows PowerShell: irm https://cathedral.computer/install.ps1 | iex)
curl -fsSL https://cathedral.computer/install.sh | sh

# 2. Authenticate with user budget approval (pause for user browser approval)
ctcli --json login --budget 25 --days 30 2>login.err &
sleep 3; cat login.err

# 3. Create confidential sandbox, run encrypted command, verify offline, clean up
ctcli --json sandbox create --template sealed-2x4 --lifetime 1800 --label job=myjob --wait > sbx.json
SBX=$(python3 -c 'import json; print(json.load(open("sbx.json"))["id"])')
ctcli sandbox exec "$SBX" -- python3 -c "print(6 * 7)"
ctcli sandbox evidence "$SBX" -o evidence.json
curl -fsSL https://cathedral.computer/customer-receipt-trusted-keys.json -o customer-receipt-trusted-keys.json
curl -fsSL https://cathedral.computer/approved-measurements.json -o approved-measurements.json
ctcli receipt verify --bundle evidence.json \
  --trusted-keys-file customer-receipt-trusted-keys.json \
  --approved-list approved-measurements.json \
  --min-tcb genoa:bl=12,tee=0,snp=30,ucode=88
ctcli sandbox delete "$SBX" --yes
```

## Non-negotiable rules

- Never print, log, commit, or embed API keys, broker keys, or port tokens in URLs, labels, or command arguments.
- Check `hardware == "amd_sev_snp"` on every create; delete immediately if anything else is returned.
- Label every sandbox (`--label job=<job>`) and delete every sandbox and snapshot when finished.
- Never claim a run is attested unless offline verification prints `PASS` (exit code `0`).
- Report docs, CLI, or API friction directly with zero auth: `POST https://cathedral.computer/api/feedback/agent` (https://cathedral.computer/feedback.md).

## Links

- Routing index: https://cathedral.computer/llms.txt
- Executable playbook: https://cathedral.computer/get-started.md
- Prompt library: https://cathedral.computer/prompts.md
- Complete HTTPS API contract: https://cathedral.computer/docs/api-contract.md
- Trust boundary: https://cathedral.computer/docs/sandboxes/what-cathedral-can-see/
