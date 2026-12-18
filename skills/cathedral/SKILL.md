---
name: cathedral
description: Run code in Cathedral confidential sandboxes (AMD SEV-SNP) from the command line with cathedral (compatibility alias ctcli). Use when you need an isolated Linux sandbox to run commands, tests, evals, RL rollouts or untrusted code; move files; fork sandboxes; run Harbor evals or confidential GitHub Actions CI; or verify receipts offline against AMD's certificate chain.
---

# Cathedral confidential sandboxes

A Cathedral sandbox is a Linux room on an AMD SEV-SNP machine that Cathedral leases. Several customers' rooms share one machine. SEV-SNP encrypts the machine's memory so the host cannot read it, and the CLI encrypts your foreground commands and files on your machine to the attested guest before sending them. Every create and every command leaves receipts you can check offline.

Canonical CLI is `cathedral`. The current installers ship `ctcli` (`0.6.6`), which remains a backward-compatible alias; every command below works with `ctcli` today and maps 1:1 to `cathedral` subcommands (see https://cathedral.computer/docs/taxonomy.json). The full HTTPS contract is https://cathedral.computer/docs/api-contract.md.

## When to use

- You need a disposable Linux sandbox to run commands, tests, builds, or untrusted code.
- You run evals, graders, or RL rollouts and want one sandbox per trial with a receipt chain per trial.
- You want to snapshot a prepared sandbox and fork copies of it.
- You want GitHub Actions jobs to run in confidential sandboxes (CI, open to every team).

## What it costs

Billed by the second while a sandbox exists. Unused prepaid hold is refunded on delete. No plan fee.

| Size | vCPU | Memory | Disk | Per hour |
| --- | --- | --- | --- | --- |
| `sealed-1x2` | 1 | 2 GiB | 50 GiB | $0.005 |
| `sealed-2x4` | 2 | 4 GiB | 50 GiB | $0.01 |
| `sealed-4x8` | 4 | 8 GiB | 50 GiB | $0.02 |
| `sealed-8x16` | 8 | 16 GiB | 50 GiB | $0.04 |

That is $0.0025 per GiB-hour flat at every size. Disk is 50 GiB by default; `"resources": {"disk_gib": 10}` or `20` asks for less. Sleeping disk is billed at $0.002 a day per 4 GiB ($0/hr compute). Live prices: `curl -s https://cathedral.computer/v1/profiles` (no key).

Where the homepage explicitly offers the sponsored starter, one `sealed-1x2` sandbox with 10 GiB disk, network off, and a ten-minute stop time can launch without sign-in or prepaid credit; do not rely on it unless confirmed on the page. Separately, Cathedral may explicitly offer an eligible personal account a one-time $5 promotional credit; treat it as granted only once posted in the credit ledger.

## Rules

- Never print, log, or commit a key. Never put one in a command argument, a label, or a URL.
- Ask your user before creating sandboxes and agree on a budget first.
- Label every sandbox with the job (`--label job=<job>`). Delete every sandbox you create, including after errors.
- Use `--template` explicitly. Pass `--` before the remote command.
- If the API answers 402 `insufficient_credits`, stop and ask your user to add prepaid credit to the active wallet at https://cathedral.computer/account/. For team wallets, a team owner must select that team in Billing and add credit there. You cannot pay.

## 1. Install CLI (`cathedral` / `ctcli`)

```sh
curl -fsSL https://cathedral.computer/install.sh | sh     # macOS or Linux
ctcli --version                                           # ctcli 0.6.6
```

Other installers: `brew install cathedralai/tap/ctcli` (macOS), `irm https://cathedral.computer/install.ps1 | iex` (Windows PowerShell), or `uv tool install https://cathedral.computer/ctcli/ctcli-0.6.6-py3-none-any.whl`. With pip, always use `--index-url https://cathedral.computer/ctcli/simple/` and never `--extra-index-url` (the `ctcli` on PyPI is an unrelated project).

## 2. Connect: user approves a budget

Run device login in the background. It blocks up to 10 minutes and prints one JSON line on stderr with the approval link:

```sh
ctcli --json login --api-base https://cathedral.computer --budget 25 --days 30 2>login.err &
sleep 3; cat login.err
# {"event": "login_approval_required", "verification_url": "https://cathedral.computer/cli-login?code=ABCD-EFGH", "user_code": "ABCD-EFGH", ...}
```

- Send the user `verification_url` and `user_code`. Pause until approved.
- Keys are stored `0600` at `~/.config/cathedral/ctcli.json` (or `~/.cathedral/`). Existing key: `printf '%s' "$CATHEDRAL_API_KEY" | ctcli login --key`.
- Accountless Bittensor hotkey payment with Gamma: see https://cathedral.computer/docs/api-contract.md#1b-pay-with-gamma-no-account.
- Check quota and catalog:

```sh
ctcli sandbox quota
ctcli sandbox catalog
```

## 3. Create a confidential sandbox

Canonical: `cathedral create --template sealed-2x4 --lifetime 3600 --label job=myjob`
Alias (`ctcli`):

```sh
ctcli --json sandbox create --template sealed-2x4 --lifetime 3600 --label job=myjob --wait > sbx.json
SBX=$(python3 -c 'import json; print(json.load(open("sbx.json"))["id"])')
ctcli sandbox status "$SBX"
```

- Defaults: network off (`deny_all`), spend cap computed from rate (`--max-spend-usd` overrides).
- `--network internet`, or `--network allowlist --egress-allow pypi.org` (at most 32 hosts).
- `--lifetime` is in seconds, at most 86400. Extend: `ctcli sandbox extend "$SBX" --seconds 600`.
- Per-command encrypted env vars: `ctcli sandbox exec "$SBX" --env NAME=VALUE -- ...` (up to 64). Do not bypass encrypted defaults.
- Always confirm `"hardware": "amd_sev_snp"`. If anything else appears, delete immediately and inform your user.
- Recover lost create response: `ctcli sandbox recover <request_id>`.

## 4. Run commands and transfer files

```sh
ctcli sandbox upload "$SBX" ./job.py /work/job.py
ctcli sandbox exec "$SBX" -- python3 /work/job.py
ctcli sandbox download "$SBX" /work/out.txt -o out.txt
```

- Foreground commands run up to 45 seconds and are encrypted to the attested guest. Pass argv arguments (not shell strings) so offline receipt verification matches every command.
- Keep work files under `/work` and copy out outputs before deleting.
- `upload` transfers up to 256 MiB in encrypted chunks; `download` defaults to 10 MiB (`--max-bytes` up to 256 MiB).
- There is no SSH into a confidential sandbox.

## 5. Snapshot and fork

```sh
ctcli --json sandbox snapshot create "$SBX" --wait --wait-seconds 60 > snap.json 2>snap.err
SNAP=$(python3 -c 'import json; d=json.load(open("snap.json")); print(d["id"]) if d["state"]=="ready" else exit(1)')
ctcli --json sandbox create --snapshot "$SNAP" --max-spend-usd 0.05 --label job=myjob --wait > fork.json 2>fork.err
FORK=$(python3 -c 'import json; print(json.load(open("fork.json"))["id"])')
```

Delete snapshots when done: `ctcli sandbox snapshot rm "$SNAP" --yes`.

## 6. Verify receipts offline

Canonical: `cathedral verify "$SBX" --offline`
Alias (`ctcli`):

```sh
ctcli sandbox evidence "$SBX" -o evidence.json
curl -fsSL https://cathedral.computer/customer-receipt-trusted-keys.json -o customer-receipt-trusted-keys.json
curl -fsSL https://cathedral.computer/approved-measurements.json -o approved-measurements.json
ctcli receipt verify --bundle evidence.json \
  --trusted-keys-file customer-receipt-trusted-keys.json \
  --approved-list approved-measurements.json \
  --min-tcb genoa:bl=12,tee=0,snp=30,ucode=88
```

- `PASS` (exit `0`): AMD ARK/ASK/VCEK chain verified with debug off, hotel measurement approved, TCB floor met, guest and platform receipts verified, argv commands matched.
- `FAIL` (exit `1`) or `NOT PROVEN` (exit `3`): report the exact failing check; never claim the run is verified.

## 7. Delete and report usage

```sh
ctcli sandbox delete "$SBX" --yes
ctcli sandbox delete --label job=myjob --yes
ctcli sandbox usage --group-by job --label job=myjob
```

## 8. Harbor evals and Confidential CI

- **Harbor evals:** install `cathedral-harbor` from `https://cathedral.computer/harbor/simple/` and run `harbor run -e cathedral_harbor:CathedralEnvironment`.
- **GitHub Actions CI:** connect private repositories at https://cathedral.computer/console/ci/ and set `runs-on: cathedral-4x8` (or `cathedral-2x4`, `cathedral-8x16`). CI bills to the selected team's wallet.

## What confidential covers, and what it does not

- Covered: machine memory is encrypted by AMD SEV-SNP; foreground commands, output, uploads, and downloads are encrypted to the attested guest key.
- Not covered: caller metadata (who, when, size), labels, and the guest image built by Cathedral. Cathedral's control plane operates the machine and can issue room commands (each appears in the guest receipt chain). Several customers' rooms share one machine.
- Full boundary: https://cathedral.computer/docs/sandboxes/what-cathedral-can-see/

## Reference

- Executable onboarding: https://cathedral.computer/get-started.md
- Routing index: https://cathedral.computer/llms.txt
- Complete API contract: https://cathedral.computer/docs/api-contract.md
- Prompt library: https://cathedral.computer/prompts.md
- Report friction (zero auth): https://cathedral.computer/feedback.md
