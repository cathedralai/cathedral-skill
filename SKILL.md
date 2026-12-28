---
name: cathedral
description: Run code, computer-use desktops, parallel evals and RL rollouts, QA swarms, CI, and confidential web app previews in Cathedral AMD SEV-SNP sandboxes ($0.01/hr for 2 vCPU / 4 GiB) using cathedral or ctcli, with offline cryptographic receipt verification.
---

# Cathedral Confidential Compute (Router Skill)

Cathedral runs isolated Linux sandboxes and desktops on AMD SEV-SNP hardware with hardware-encrypted memory at **$0.0025 per GiB-hour flat** ($0.01/hr for `sealed-2x4`, 50 GiB disk included, billed by the second). Every create, command, and file transfer emits receipts you can verify offline against AMD's ARK/ASK/VCEK certificate chain.

`ctcli 0.7.0` installs both `cathedral` and `ctcli` pointing to the same CLI entrypoint; every command below works identically with either name.

## Pick the right skill for the task

- **Full reference, integrations & CI / Harbor evals:** `skills/cathedral/SKILL.md`
- **Confidential coding sandboxes, files, batch, snapshots & forks:** `skills/cathedral-sandbox/SKILL.md`
- **Computer-use desktops, Chromium & live browser viewer:** `skills/cathedral-computer-use/SKILL.md`
- **Offline AMD SEV-SNP attestation & Ed25519 receipt verification:** `skills/cathedral-verify/SKILL.md`
- **Confidential web app deploys & HTTPS port previews:** `skills/cathedral-deploy/SKILL.md`
- **5-pod live Docs-vs-Reality QA swarm:** `skills/cathedral-qa-swarm/SKILL.md`

## Fast onboarding flow

Read https://cathedral.computer/get-started.md and execute steps directly, pausing only for user login approval:

```sh
# 1. Install CLI (macOS / Linux; Windows PowerShell: irm https://cathedral.computer/install.ps1 | iex)
curl -fsSL https://cathedral.computer/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"

# 2. Authenticate with user budget approval (pause for user browser approval)
cathedral --json login --budget 25 --days 30 2>login.err &
sleep 3; cat login.err

# 3. Create confidential sandbox, run encrypted command, verify offline, clean up
cathedral --json sandbox create --template sealed-2x4 --lifetime 1800 --label job=myjob --wait > sbx.json
SBX=$(python3 -c 'import json; print(json.load(open("sbx.json"))["id"])')
cathedral sandbox exec "$SBX" -- python3 -c "print(6 * 7)"
cathedral sandbox evidence "$SBX" -o evidence.json
curl -fsSL https://cathedral.computer/customer-receipt-trusted-keys.json -o customer-receipt-trusted-keys.json
curl -fsSL https://cathedral.computer/approved-measurements.json -o approved-measurements.json
cathedral receipt verify --bundle evidence.json \
  --trusted-keys-file customer-receipt-trusted-keys.json \
  --approved-list approved-measurements.json \
  --min-tcb genoa:bl=12,tee=0,snp=30,ucode=88
cathedral sandbox delete "$SBX" --yes
```

## Non-negotiable rules

- Never print, log, commit, or embed API keys, broker keys, or port tokens in URLs, labels, or command arguments.
- Check `hardware == "amd_sev_snp"` on every create; delete immediately if anything else is returned.
- Label every sandbox (`--label job=<job>`) and delete every sandbox and snapshot when finished.
- Never claim a run is attested unless offline verification prints `PASS` (exit code `0`).
- If the API answers 402 `insufficient_credits`, ask your user to add prepaid credit at https://cathedral.computer/console/?view=billing. An agent cannot pay.

## Links

- Full agent guide: https://cathedral.computer/llms.txt
- Short HTTPS agent contract: https://cathedral.computer/agents.md
- Executable onboarding: https://cathedral.computer/get-started.md
- OpenAPI spec: https://cathedral.computer/openapi.json
- Offline browser verifier: https://cathedral.computer/verify/
- Trust boundary: https://cathedral.computer/docs/sandboxes/what-cathedral-can-see/
