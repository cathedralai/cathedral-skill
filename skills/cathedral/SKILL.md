---
name: cathedral
description: Run code in Cathedral confidential sandboxes (AMD SEV-SNP) from the command line with ctcli. Use when you need an isolated Linux sandbox to run commands, tests, evals, RL rollouts or untrusted code; when you need to move files in and out, fork a running sandbox, run background jobs, run Harbor evals, or run GitHub Actions jobs in a confidential sandbox; or when you need receipts you can verify offline against AMD's certificate chain.
---

# Cathedral confidential sandboxes

A Cathedral sandbox is a Linux room on an AMD SEV-SNP machine. SEV-SNP encrypts the machine's memory so the host cannot read it, and ctcli encrypts your commands and files on your machine to the attested guest before it sends them. Every create and every command leaves receipts you can check offline.

This skill drives everything with `ctcli`. The HTTPS contract behind it is https://cathedral.computer/agents.md. Cathedral is in live testing.

## When to use

- You need a disposable Linux sandbox to run commands, tests, builds or untrusted code.
- You run evals, graders or RL rollouts and want one sandbox per trial, with a receipt chain per trial.
- You want to snapshot a prepared sandbox and fork copies of it.
- You want GitHub Actions jobs to run in confidential sandboxes (CI, open to every team).

## What it costs

Billed by the second while a sandbox exists. Unused prepaid time is refunded on delete. No plan fee.

| Size | vCPU | Memory | Disk | Per hour |
| --- | --- | --- | --- | --- |
| `sealed-1x2` | 1 | 2 GiB | 50 GiB | $0.005 |
| `sealed-2x4` | 2 | 4 GiB | 50 GiB | $0.01 |
| `sealed-4x8` | 4 | 8 GiB | 50 GiB | $0.02 |
| `sealed-6x12` | 6 | 12 GiB | 50 GiB | $0.03 |
| `sealed-8x16` | 8 | 16 GiB | 50 GiB | $0.04 |
| `sealed-12x24` | 12 | 24 GiB | 50 GiB | $0.06 |

That is $0.0025 per GiB-hour at every size. Desktop sandboxes (`"template": "desktop"`) default to `sealed-4x8` (4 vCPU, 8 GiB, `$0.02/hr`). Disk is 50 GiB by default; `"resources": {"disk_gib": 10}`, 20 or 100 asks for another size (`resources.disk_gib`, never top-level). The first 50 GiB of disk is in the price; a 100 GiB disk adds $0.02 a month for each GiB above 50, billed by the second while the sandbox runs. An asleep sandbox pays only for its disk: $0.002 a day per 4 GiB, nothing for vCPU or memory. Compute is $0.00/hr while asleep. Live prices: `curl -s https://cathedral.computer/v1/profiles` (no key).

New verified personal accounts get 1 hour free on sign-in (1 per account, offline 4 vCPU / 8 GiB desktop, subject to daily capacity). New accounts do not include free signup credit. Key issuance is free. Paid work needs prepaid USD credit from $5 (500 hours on a 2 vCPU sandbox at $0.01/hr, or 250 hours on a 4 vCPU desktop at $0.02/hr), added by a person in [Console Billing](https://cathedral.computer/console/?view=billing). An agent cannot pay.

Same shapes elsewhere, compute and memory only, from each vendor's public pricing page on 18 Nov 2026:

| Per hour | Cathedral | E2B | Daytona |
| --- | --- | --- | --- |
| 2 vCPU, 4 GiB | $0.01 | $0.1656 | $0.1656 |
| 8 vCPU, 16 GiB | $0.04 | not listed | $0.6624 |
| Billing | per second | per second | per second |
| Free offer | 1 hour free on sign-in (verified personal account, offline 4 vCPU / 8 GiB desktop); no free signup credit | $100 once (Hobby) | $200 included |

E2B: $0.000014 per vCPU-second plus $0.0000045 per GiB-second, memory listed up to 8 GiB, custom sizes on Pro at $150 a month (https://e2b.dev/pricing). Daytona: $0.0504 per vCPU-hour plus $0.0162 per GiB-hour, storage above 5 GiB extra (https://www.daytona.io/pricing). Check those pages before you quote them; prices change.

## Rules

- Never print, log or commit a key. Never put one in a command argument, a label or a URL.
- Ask your person before you create sandboxes, and agree a budget first.
- Label every sandbox with the job (`--label job=<job>`). Delete every sandbox you create, including after errors.
- Use `--template` explicitly. Pass `--` before the remote command.
- If the API says 402 `insufficient_credits`, stop and ask your person to add prepaid credit to the wallet used by the request at https://cathedral.computer/console/?view=billing. If it uses a team wallet, the team's owner must select that team in Billing and add credit there. Do not tell them to sign in again or open the console expecting a grant. You cannot pay.

## 1. Install ctcli

Pinned live release: `ctcli 0.7.0`. Run the installer (it verifies the pinned SHA-256 internally before installing, and tries `uv`, `pipx`, then `pip`, falling back to the release archive if pip cannot install):

```sh
curl -fsSL https://cathedral.computer/install.sh | sh     # macOS or Linux
export PATH="$HOME/.local/bin:$PATH"
ctcli --version                                           # ctcli 0.7.0
```

To download and verify the wheel yourself before installing (without piping a script into `sh` or installing into the system Python):

```sh
curl -fsSL https://cathedral.computer/ctcli/ctcli-0.7.0-py3-none-any.whl -o ctcli-0.7.0-py3-none-any.whl \
  && echo "8859ed2d78f0b7b3034658f4c83821382533a90409cfc1312c7b821939d672ef  ctcli-0.7.0-py3-none-any.whl" | (if command -v sha256sum >/dev/null 2>&1; then sha256sum -c -; else shasum -a 256 -c -; fi) \
  && if command -v uv >/dev/null 2>&1; then uv tool install ./ctcli-0.7.0-py3-none-any.whl; \
     elif command -v pipx >/dev/null 2>&1; then pipx install ./ctcli-0.7.0-py3-none-any.whl; \
     else python3 -m venv .venv && .venv/bin/pip install "cryptography>=42" && .venv/bin/pip install --no-deps ./ctcli-0.7.0-py3-none-any.whl; fi
```

Or install with `pip --require-hashes` in a venv from Cathedral's exclusive index (`--index-url`, never `--extra-index-url`: the `ctcli` on PyPI is a different project; `cryptography>=42` comes from PyPI in its own step and should be hash-locked in your own lockfile if you require full transitive pinning):

```sh
cat <<'EOF' > ctcli-requirements.txt
ctcli==0.7.0 \
    --hash=sha256:8859ed2d78f0b7b3034658f4c83821382533a90409cfc1312c7b821939d672ef \
    --hash=sha256:60a8cc11de1bed8a86628701f7849d41f64365138dd6694e6c0bdec8ed6e060f
EOF
python3 -m venv .venv \
  && .venv/bin/pip install "cryptography>=42" \
  && .venv/bin/pip install --no-deps --require-hashes --index-url https://cathedral.computer/ctcli/simple/ -r ctcli-requirements.txt
```

Other ways for `ctcli 0.7.0` (which also installs the `cathedral` command alias, e.g. `cathedral sandbox create --wait` or `ctcli sandbox create --wait`): `brew install cathedralai/tap/ctcli` (macOS, SHA-256 pinned in formula), `uv tool install https://cathedral.computer/ctcli/ctcli-0.7.0-py3-none-any.whl` (verify the `.sha256` sidecar first for offline audit), `pipx install https://cathedral.computer/ctcli/ctcli-0.7.0-py3-none-any.whl`, or `irm https://cathedral.computer/install.ps1 | iex` (Windows PowerShell, verifies the pinned wheel SHA-256 before installing). With the venv option above, run `.venv/bin/ctcli`.

## 2. Connect: your person approves a budget

Run the device login in the background. It blocks up to 10 minutes and prints one JSON line on stderr with the approval link.

```sh
ctcli --json login --api-base https://cathedral.computer --budget 25 --days 30 2>login.err &
sleep 3; cat login.err
# {"event": "login_approval_required", "verification_url": "https://cathedral.computer/cli-login?code=ABCD-EFGH", "user_code": "ABCD-EFGH", ...}
```

- Send your person the `verification_url` and `user_code`. The page shows what the key can do, its budget and its expiry; they can lower both. If they have no account, the same page signs them up (Google or an email link).
- The key it mints can create, run and delete sandboxes and read the balance. It cannot buy credit. It stops at its budget (402 `key_budget_exceeded`) and at its expiry.
- ctcli saves the key 0600 at `~/.config/cathedral/ctcli.json` and never prints it. A key you already have: `printf '%s' "$CATHEDRAL_API_KEY" | ctcli login --key`.
- Check your room limit and the catalog:

```sh
ctcli sandbox quota
ctcli sandbox catalog
```

## 3. Create a confidential sandbox

```sh
ctcli --json sandbox create --template sealed-2x4 --lifetime 3600 --label job=myjob --wait > sbx.json
SBX=$(python3 -c 'import json;print(json.load(open("sbx.json"))["id"])')
ctcli sandbox status "$SBX"
```

- Defaults: `ctcli sandbox create` defaults network to `deny_all` (the raw HTTP API `POST /v1/sandboxes` defaults to `internet`), and a spend cap ctcli computes from the rate. Set your own with `--max-spend-usd`.
- `--network internet`, or `--network allowlist --egress-allow pypi.org` (1 to 256 hostnames or public IPv4 `/16` or narrower CIDRs). Switch egress live on a running sandbox with `PUT /v1/sandboxes/{id}/network`.
- Custom public images: `ctcli sandbox create --image` selects a catalog template image only. To run an arbitrary public OCI registry image (`ghcr.io/you/app@sha256:...`), send `"image"` on HTTPS `POST /v1/sandboxes` (or register by digest via `POST /v1/images/import`). For fleets of 1 to 1,000 sandboxes at once, use `POST /v1/sandboxes/batch`.
- Best-effort persistent workspaces: attach a named `/workspace` volume with `--workspace my-ws`; list with `ctcli sandbox workspaces list` (`GET /v1/sandboxes/workspaces`) and delete with `ctcli sandbox workspaces delete <name> --yes` (`DELETE /v1/sandboxes/workspaces/{workspace}`; host-local best effort, see https://cathedral.computer/docs/sandboxes/persistent/).
- Pause, resume, sleep and direct fork: `POST /v1/sandboxes/{id}/pause` and `POST /v1/sandboxes/{id}/resume` (or bulk label `POST /v1/sandboxes/pause?label=k=v` and `.../resume?label=k=v`) freeze/thaw running rooms (paused rooms remain billed until deleted or expired; an idle pause does not lower the price either). `POST /v1/sandboxes/{id}/sleep`, `.../wake`, and `.../fork` are not yet open to customers (`404 sandbox_not_found` while off). Separately, `auto_sleep_seconds` (300 to 86400, mutually exclusive with `idle_pause_seconds`) currently returns `422` while disabled (not 404, no pilot scope; the edge may return a generic `422` without a detail code).
- `--lifetime` is in seconds (default 3600; bounded HTTPS creates allow at most 86400, and `ctcli` enforces the catalog's `max_lifetime_seconds`). For no 24-hour cap on a paid account, use raw HTTPS `POST /v1/sandboxes` and omit `lifetime_seconds` or pass `"keep_alive": true` (free-credit-only accounts and trials keep the 24-hour total limit). Extend a running sandbox: `ctcli sandbox extend "$SBX" --seconds 600`.
- Variables & encrypted guest secrets: `--env-var` and `--env-file` at create are refused by default (`sealed_env_at_create_not_ready`), because they are not encrypted to the guest yet. Pass per-command env with `ctcli sandbox exec "$SBX" --env NAME=VALUE -- ...` (up to 64, encrypted), or encrypt a secret directly to `/run/secrets/<name>` inside the attested guest with `ctcli sandbox secret seal "$SBX" --name OPENAI_API_KEY --value-file ~/.config/cathedral/openai-key --send` (see https://cathedral.computer/docs/sandboxes/secrets/). Keep the encrypted path; do not bypass the refusal.
- Check `"hardware": "amd_sev_snp"` in the answer. If it says anything else, delete the sandbox and tell your person.
- If the create answer is lost, `ctcli sandbox recover <request_id>` (printed on stderr) finishes the same create without a second sandbox.
- Sold out (503 `sealed_capacity_unavailable` and similar): nothing was charged. Wait `Retry-After`, then create again.

## 4. Run commands

```sh
ctcli sandbox exec "$SBX" -- python3 -c 'print(6 * 7)'
ctcli sandbox exec "$SBX" -- sh -c 'cd /work && ls -la'
```

- A foreground command runs at most 45 seconds and is encrypted to the attested guest. ctcli exits with the command's exit code. Direct plaintext HTTPS calls to `/v1/sandboxes/{id}/exec` are still accepted today; mark them `X-Cathedral-Unsealed: 1` (planned to become required after a notice period). `cathedral-verifiers` 0.2.0 also sends commands, files, and create-time env vars through Cathedral's API in plaintext and refuses unless opted in with `unsealed=True` or `CATHEDRAL_VERIFIERS_UNSEALED=1`; `ctcli` is the encrypted path.
- The command is argv. Use `sh -c '...'` for shell syntax.
- There is no SSH into a confidential sandbox. Terminals on `/v1/sandboxes/{id}/terminals` open in `line` mode by default (`cd` and shell variables do not carry over across commands); for interactive PTY sessions over WebSocket, create the terminal with `"mode": "pty"` (otherwise `ws-ticket` returns `409 terminal_mode_line`) and connect via `POST /v1/sandboxes/{id}/terminals/{tid}/ws-ticket` -> `WS /v1/sandboxes/{id}/terminals/{tid}/ws`. For desktop sandboxes (`"template": "desktop"`), `GET /v1/sandboxes/{id}/desktop` reads status and `POST .../desktop` returns a 10-minute connect link (does not start a desktop); desktop control (`GET .../desktop/screenshot`, `POST .../desktop/input`), human takeover (`GET .../desktop/control`, `POST .../desktop/takeover`, `POST .../desktop/handback`), and viewer links (`/v1/sandboxes/{id}/viewer-grants`) are enabled per account (ask us to enable; takeover and viewer links return `503 desktop_takeover_not_enabled` when off). To expose an HTTP service or deploy a zip app over HTTPS (`https://<port>-<id>.cathedralusercontent.com/`), use `POST /v1/sandboxes/{id}/ports`, `PUT /v1/sandboxes/{id}/deploy/zip`, or `ctcli deploy` (see https://cathedral.computer/docs/sandboxes/deploy/).

## 5. Upload and download files

```sh
ctcli sandbox upload "$SBX" ./job.py /work/job.py
ctcli sandbox exec "$SBX" -- python3 /work/job.py
ctcli sandbox download "$SBX" /work/out.txt -o out.txt
```

- Use paths under `/work`. Copy out what you keep before you delete.
- `upload` moves one file of up to 256 MiB, in encrypted chunks. `download` refuses files over 10 MiB unless you pass `--max-bytes` (at most 256 MiB). For bigger files, `split -b 90M`, move the parts, and join them with `cat` inside the sandbox.

## 6. Background jobs (more than 45 seconds)

Background commands are not encrypted to the guest yet. ctcli refuses `--timeout` above 45, `--detach` and `--follow` with `sealed_background_not_ready`. Keep the encrypted defaults and split work into foreground commands of at most 45 seconds. Do not bypass this refusal for confidential work.

## 7. Snapshot and fork

A snapshot saves a running sandbox's disk (its image changes and `/work`) on its machine. Running processes and memory are not kept: start services again in each fork. Each fork is a new sandbox from the snapshot, billed like any other.

```sh
ctcli --json sandbox snapshot create "$SBX" --wait --wait-seconds 60 > snap.json 2>snap.err
SNAP=$(python3 -c 'import json;d=json.load(open("snap.json"));print(d["id"]) if d["state"]=="ready" else exit(1)')
ctcli --json sandbox create --snapshot "$SNAP" --max-spend-usd 0.05 --label job=myjob --wait > fork.json 2>fork.err
FORK=$(python3 -c 'import json;print(json.load(open("fork.json"))["id"])')
ctcli sandbox exec "$FORK" -- ls /work      # the source's files are there
```

- A fork keeps the source's size and machine; `--max-spend-usd` is required.
- Delete snapshots when done: `ctcli sandbox snapshot rm "$SNAP" --yes`. `ctcli sandbox snapshot ls` lists them. A snapshot expires after 24 hours by default (`--ttl`, at most 7 days).
- If the API answers 422 `unsupported_on_sealed_pool`, snapshots are off for your account. If a snapshot stays `creating` for more than a minute (2 of 9 did in our tests on 18 Nov 2026), remove it and take a new one.

## 8. Verify receipts

Each command leaves two receipts: a platform receipt from Cathedral's API, and a guest receipt signed inside the confidential guest by a key that the machine's AMD SEV-SNP attestation report commits to. Check both offline:

```sh
ctcli sandbox evidence "$SBX" -o evidence.json
curl -fsSO https://cathedral.computer/customer-receipt-trusted-keys.json
curl -fsSO https://cathedral.computer/approved-measurements.json
ctcli receipt verify --bundle evidence.json \
  --trusted-keys-file customer-receipt-trusted-keys.json \
  $(python3 -c 'import json;print(" ".join("--approved-measurement "+m["measurement"] for m in json.load(open("approved-measurements.json"))["measurements"]))')
```

- `PASS` (exit 0): the SEV-SNP report and AMD's ARK, ASK and VCEK chain verified with debug off, the measurement is on the approved list, every guest receipt verified, the platform receipt chain verified against the pinned key, and each command matched its guest receipt.
- `FAIL` (exit 1) or `NOT PROVEN` (exit 3): the output names the line that failed. Report it; do not call the result verified.
- Pin the two downloaded files through a channel you trust before you rely on them. The approved list is Cathedral's list of the guest builds it runs; those builds are not yet reproducible from source outside Cathedral.
- A receipt proves which command ran where, not that your code is correct. You can also verify receipts and AMD SEV-SNP attestation offline in a browser at https://cathedral.computer/verify/.
- ctcli 0.6.1 accepts the `claim` guest receipt of a sandbox that starts from a pre-made room and the `exec_cancel` receipt of a cancelled command. ctcli 0.6.0 answers FAIL on both: update ctcli, and report such a FAIL from 0.6.0 as that gap, not as a failed run.

## 9. Delete

```sh
ctcli sandbox delete "$SBX" --yes
ctcli sandbox delete --label job=myjob --yes      # every live sandbox of the job
ctcli sandbox list
ctcli sandbox usage --group-by job --label job=myjob
```

Billing stops when the delete is accepted. Report one line per job: sandboxes created, failed, still running, and the cost from `usage`.

## 10. Integrations (MCP, Harbor, E2B, Cua, Prime RL Verifiers)

Full setup and current status for every integration live at https://cathedral.computer/docs/integrations/:

- **Harbor and Terminal-Bench (`cathedral-harbor-sealed` 0.1.0 and `cathedral-harbor` 0.1.12)**: runs each trial in its own `$0.01/hr` (`sealed-2x4`) confidential sandbox. Install `cathedral-harbor-sealed` `0.1.0` for Harbor `0.21` to `0.31` with encrypted command and file transfers (`cathedral_harbor_sealed:CathedralHarborEnvironment`, Python 3.12 or newer; pulls `ctcli` from the same index), or `cathedral-harbor` `0.1.12` (`cathedral_harbor:CathedralEnvironment`, Harbor `0.21` / `harbor<0.22`) for `cathedral_harbor.trl`, `cathedral_harbor.terminal_bench`, and Docker Compose helpers (see https://cathedral.computer/docs/other-products/evals/).

```sh
python3 -m venv .venv
.venv/bin/pip install --index-url https://cathedral.computer/harbor/simple/ cathedral-harbor-sealed
export CATHEDRAL_API_KEY="$(python3 -c 'import json,os;print(json.load(open(os.path.expanduser("~/.config/cathedral/ctcli.json")))["auth"]["api_key"])')"
.venv/bin/harbor run -d terminal-bench@2.0 -i chess-best-move -a oracle \
  -e cathedral_harbor_sealed:CathedralHarborEnvironment -n 1
```

- `-n` is how many trials run at once. Each trial's sandbox is labelled with the Harbor job id and deleted when the trial ends.
- Settings: `CATHEDRAL_TEMPLATE` (size), `CATHEDRAL_LIFETIME_SECONDS`, `CATHEDRAL_MAX_SPEND_USD`, `CATHEDRAL_JOB_LABEL`.
- A task needs a prebuilt registry image; a sandbox create does not build a Dockerfile (one that is only `FROM` and `WORKDIR` runs on its `FROM` image).
- The oracle agent replays the reference solution, so its reward is not a model score.
- **Prime RL Verifiers (`cathedral-verifiers` 0.2.0)**: install in one command (`pip install --index-url https://cathedral.computer/verifiers/simple/ cathedral-verifiers`, Python 3.12+, zero external dependencies; exports `CathedralSandboxClient`, `CathedralVerifiersEnv`, and `filter_valid_rollouts`) for confidential RL rollout loops on `$0.01/hr` (`sealed-2x4`) sandboxes. `cathedral-verifiers` `0.2.0` sends commands, files, and create-time env vars through Cathedral's API in plaintext and refuses unless opted in with `unsealed=True` or `CATHEDRAL_VERIFIERS_UNSEALED=1`; `ctcli` is the encrypted path.
- **Cua Desktops (`cua-runtime-cathedral` 0.1.0)**: install in one command (`pip install --index-url https://cathedral.computer/cua/simple/ cua-runtime-cathedral`, Python 3.12+, pulls `cryptography>=42` and `ctcli>=0.6.6`, implements `CUA_RUNTIME_PROTOCOL=1`) for `$0.02/hr` (`desktop`, 4 vCPU / 8 GiB) and `$0.01/hr` (`sealed-2x4`) confidential desktops, symlink into `~/.cua/runtime-providers/cua-runtime-cathedral`, and verify with `cua-runtime-cathedral info`. You can also launch a desktop directly via `"template": "desktop"`.
- **MCP (`cathedral-mcp`) and Coding Agents**: install `cathedral-mcp==0.3.0` + `ctcli==0.6.6` from `https://cathedral.computer/ctcli/simple/` (11 tools including `deploy_folder`, `deploy_status`, and `deploy_logs`; `deploy_folder` uploads the folder in plaintext through Cathedral's API and refuses unless the plaintext opt-out is enabled with `deploy_needs_unsealed`; see https://cathedral.computer/docs/agents/mcp/) for Claude Code, Claude Desktop, Codex, Cursor, and OpenClaw. Always use absolute paths in JSON/TOML MCP configs, never `~`.
- **E2B SDK Drop-In**: point stock Python (`e2b==2.49.1`) or JS (`e2b@2.63.0`) E2B SDKs at `E2B_DOMAIN=sandbox.cathedral.computer` with `E2B_API_KEY` (plaintext through the API; see https://cathedral.computer/docs/sandboxes/e2b/).

## 11. CI: GitHub Actions in confidential sandboxes

Each job runs in its own confidential sandbox (50 GiB disk), billed by the second. Full guide: https://cathedral.computer/docs/ci/. Your person sets it up in the console; an API key cannot.

CI is open to every team: default cap starts at 2 jobs at once and 25 USD a month per team; team owners or admins can adjust `monthly_spend_limit_usd` self-serve up to 1,000 USD a month via `PATCH /v1/ci/limits` (CI configuration changes require a signed-in owner or admin browser session; API keys return `403 session_required`; ask us if you need more than 1,000 USD/month or higher concurrency). CI `extra_egress` caps at 32 entries.

CI is billed to the selected team's wallet. The personal 1-hour free desktop trial does not fund a team wallet; a team owner adds team credit before jobs start.

1. Your person opens https://cathedral.computer/console/ci/ in a team.
2. A Cathedral team owner or admin, who is also an owner or admin of the GitHub organization or account, presses "Connect GitHub", installs the Cathedral CI app and picks private repositories. Public repositories are refused for now: their jobs are never picked up.
3. You put one Cathedral label in `runs-on`, and nothing else:

```yaml
name: CI
on: [push, pull_request]
jobs:
  test:
    runs-on: cathedral-4x8      # or cathedral-2x4, cathedral-8x16
    steps:
      - uses: actions/checkout@v4
      - run: make test
```

Labels: `cathedral-2x4` (2 vCPU, 4 GiB, $0.01/hr), `cathedral-4x8` (4 vCPU, 8 GiB, $0.02/hr), `cathedral-8x16` (8 vCPU, 16 GiB, $0.04/hr).

## 12. Workers, Persistent-disk SSH machines and Dedicated capacity

- **Workers (`sealed.v1`, https://cathedral.computer/docs/workers/):** deploy a small program (`POST /v1/workers`, `profile: "sealed.v1"`, up to 16 files / 700 KiB) with SHA-256 code binding and signed receipts per run; invoke using the command string in the `invoke.ctcli` JSON field of `GET /v1/workers/{id}` or directly via `POST /v1/workers/{id}/invoke` (`X-Cathedral-Unsealed: 1` + `Idempotency-Key` for direct HTTP). Billed at the sandbox size rate; runs cost nothing extra.
- **Persistent-disk SSH machines (`ctcli vm`, `/v1/vms`):** AMD SEV-SNP machines with persistent disk and SSH access (`/console/vms/`). Use `ctcli vm quote`, `create`, `list`, `get`, `start`, `stop`, `delete` (preview size `2 vCPU / 4 GiB / 20 GiB disk` at `$0.016/hr`; stop frees compute while keeping disk).
- **Dedicated capacity (https://cathedral.computer/pricing/):** Dedicated rooms from `$11.68/room/mo` (min 16 rooms) and Dedicated hosts from `$1,995/mo` (12-month term); estimate with `GET /v1/account/reserved-capacity/estimate` and request via `POST /v1/account/reserved-capacity`. Add card or USDC prepaid credit in https://cathedral.computer/console/?view=billing (`GET /v1/credits/packs`).

## What confidential covers, and what it does not

- Covered: the machine's memory is encrypted by AMD SEV-SNP. Cathedral checks each machine's attestation when it admits it, and publishes it. ctcli checks the attestation on your machine and encrypts foreground commands, their output, and uploads and downloads to the guest's key; Cathedral's edge, API and broker carry ciphertext.
- Not covered: who called, when, how often and how large; background jobs, processes, env values set at create, labels and anything sent with a plaintext opt-out; the guest image, which Cathedral builds. Cathedral's API and broker can send commands of their own into your room; each one appears in the guest receipt chain. Several customers' rooms share one machine, and the room runtime, not the hardware, separates them.
- Keep secrets you cannot share with Cathedral out of the sandbox. Full list: https://cathedral.computer/docs/sandboxes/what-cathedral-can-see/

## Reference

- Agent contract (HTTPS): https://cathedral.computer/agents.md
- Docs index: https://cathedral.computer/llms.txt
- Integrations (Cua, Harbor, Prime RL Verifiers, MCP, E2B): https://cathedral.computer/docs/integrations/
- GitHub Actions CI: https://cathedral.computer/docs/ci/
- Workers: https://cathedral.computer/docs/workers/
- Zero-trust browser verifier: https://cathedral.computer/verify/
- Console Billing: https://cathedral.computer/console/?view=billing
- Errors: https://cathedral.computer/docs/help/sealed-errors/
- Every ctcli command: `ctcli sandbox --help`, `ctcli sandbox <command> --help`
- Compute providers and miners on Bittensor SN94: https://cathedral.computer/miners.md
