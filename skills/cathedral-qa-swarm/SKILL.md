---
name: cathedral-qa-swarm
description: Run a 5-pod live "Docs vs Reality" QA swarm on any website, docs site, CLI, API, or agent surface inside parallel $0.01/hr Cathedral AMD SEV-SNP confidential sandboxes. Use when asked to audit docs against live production, test cold-user onboarding and copy-paste commands in clean Linux environments, verify OpenAPI/REST endpoints, check agent discovery files (/llms.txt, /agents.md, /skill.md, MCP), crawl links and installers, or run 2x visual browser QA with offline-verifiable cryptographic receipts.
---

# Cathedral QA Swarm (Docs vs Live Reality)

Run a parallel, cold-user QA audit against any target website, documentation site, CLI, SDK, or HTTP API using disposable `$0.01/hr` AMD SEV-SNP confidential sandboxes on [Cathedral](https://cathedral.computer).

Every check executes in a clean Linux sandbox (`sealed-2x4` at `$0.01/hr`, 2 vCPU / 4 GiB / 50 GiB disk; or `sealed-4x8` at `$0.02/hr` for headless browser screenshots) so stale local caches, preinstalled tools, or hidden environment variables never mask real customer bugs. A full 5-pod swarm typically finishes in a few minutes and costs less than a penny.

## Prerequisites and safety guardrails

Before creating any sandbox:

1. **Install `ctcli` and sign in with a budgeted key** (see [`skills/cathedral/SKILL.md`](../cathedral/SKILL.md) or https://cathedral.computer/skill.md):
   ```sh
   curl -fsSL https://cathedral.computer/install.sh | sh
   export PATH="$HOME/.local/bin:$PATH"
   ctcli --version
   ```
   If you are not signed in yet, run `ctcli --json login --api-base https://cathedral.computer --budget 5 --days 7` and ask your person to approve the link.
2. **Agree on target scope and budget first.** Confirm the target base URL (staging or production) and whether read-only or test-account write checks are authorized.
3. **Never run destructive mutations against production customer data.** Only create disposable test resources under a dedicated QA account/key, and delete every created resource on both sides.
4. **Never print, log, or commit secrets or API keys.** Pass target API keys into sandboxes per command via encrypted `ctcli sandbox exec "$SBX" --env TARGET_API_KEY=... -- ...` or `ctcli sandbox secret seal`, never in command arguments, labels, URLs, or screenshots.
5. **Always run explicit Step 4 cleanup (`ctcli sandbox delete --label "job=$QA_JOB" --yes --wait`) when the swarm finishes or aborts.** Every pod is also created with `--lifetime 1800` (30 minutes) as an automatic safety net so zero sandboxes stay running if a session disconnects early.

## Step 1: Discover the target surface

Before launching pods, map what the target claims to offer from its public entry points:

- **Homepage, pricing, and docs index:** `/`, `/pricing/`, `/docs/`, `/sitemap-index.xml`, `/sitemap.xml`, `/robots.txt`
- **Quickstart, CLI, and SDK guides:** install scripts (`install.sh`, `install.ps1`), package indexes, copy-paste quickstart snippets
- **HTTP API and schema:** `/openapi.json` (or Swagger/OpenAPI URL), auth model, documented status codes, rate/size limits, and defaults
- **Agent discovery and MCP:** `/llms.txt`, `/llms-full.txt`, `/agents.md`, `/skill.md`, `/agent.txt`, `/get-started.md`, MCP server setup snippets

Assign a single shared job label for the entire swarm and persist it in `./qa-artifacts/env.sh` (`chmod 600`) so subsequent shell invocations inherit the same `QA_JOB` and `TARGET_URL`:

```sh
mkdir -p ./qa-artifacts
QA_JOB="qa-swarm-$(date -u +%Y%m%d-%H%M%S)"
TARGET_URL="https://example.com"   # replace with the target site

umask 077
python3 - "$QA_JOB" "$TARGET_URL" <<'PY' > ./qa-artifacts/env.sh
import shlex, sys
print(f"export QA_JOB={shlex.quote(sys.argv[1])}")
print(f"export TARGET_URL={shlex.quote(sys.argv[2])}")
PY
chmod 600 ./qa-artifacts/env.sh
```

## Step 2: Fan out 5 parallel QA pods in Cathedral sandboxes

Launch one clean confidential sandbox per QA track (all tagged with `--label job="$QA_JOB"`). Use `--network internet` (or `--network allowlist --egress-allow <target-host>` for strict egress scoping):

| Pod | Track | Recommended template | What it verifies |
| --- | --- | --- | --- |
| **Pod 1** | Quickstart & CLI | `sealed-2x4` (`$0.01/hr`) | Cold Linux install (`curl \| sh`, `PATH`, pip/uv/npm), `--version`, `--help`, every copy-paste quickstart command |
| **Pod 2** | REST API & OpenAPI | `sealed-2x4` (`$0.01/hr`) | Documented endpoints, HTTP methods, auth requirements, default fields, validation limits, and OpenAPI schema vs live responses |
| **Pod 3** | Agent Discovery & MCP | `sealed-2x4` (`$0.01/hr`) | `/llms.txt`, `/agents.md`, `/skill.md`, MCP install & tool list, zero broken internal paths, zero stale prices or unexpanded `~` in JSON/TOML |
| **Pod 4** | Links, Redirects & Installers | `sealed-2x4` (`$0.01/hr`) | Every internal link, canonical redirect (`301`/`302`), `.md` twin, checksum/signature URL, and installer script syntax (`sh -n`) |
| **Pod 5** | Visual Browser Check | `sealed-4x8` (`$0.02/hr`) | Headless browser 2x screenshots (desktop `1440x900` & mobile `390x844`), console errors, broken images/fonts, layout overflow, table word-wrapping |

Create the pods and persist `TARGET_URL`, `QA_JOB`, `POD1`..`POD5`, and `SBX_IDS` into `./qa-artifacts/env.sh` (`chmod 600`) so every Step 3 and Step 4 shell block can load them without losing state. Do not attach `trap ... EXIT` here (coding agents run each code block in a separate shell, so an exit trap in Step 2 would delete the pods before Step 3 runs); rely on explicit Step 4 cleanup plus `--lifetime 1800` as the automatic safety net:

```sh
. ./qa-artifacts/env.sh

create_pod() {
  POD_NAME="$1"
  TEMPLATE="$2"
  OUT="./qa-artifacts/pod-${POD_NAME}.json"
  ctcli --json sandbox create \
    --template "$TEMPLATE" \
    --network internet \
    --lifetime 1800 \
    --label "job=$QA_JOB" \
    --label "pod=$POD_NAME" \
    --wait > "$OUT"
  python3 -c "import json, sys; print(json.load(open(sys.argv[1]))['id'])" "$OUT"
}

POD1=$(create_pod quickstart sealed-2x4)
POD2=$(create_pod api sealed-2x4)
POD3=$(create_pod agents sealed-2x4)
POD4=$(create_pod links sealed-2x4)
POD5=$(create_pod visual sealed-4x8)
SBX_IDS="$POD1 $POD2 $POD3 $POD4 $POD5"

umask 077
python3 - "$QA_JOB" "$TARGET_URL" "$POD1" "$POD2" "$POD3" "$POD4" "$POD5" "$SBX_IDS" <<'PY' > ./qa-artifacts/env.sh
import shlex, sys
names = ("QA_JOB", "TARGET_URL", "POD1", "POD2", "POD3", "POD4", "POD5", "SBX_IDS")
for k, v in zip(names, sys.argv[1:]):
    print(f"export {k}={shlex.quote(v)}")
PY
chmod 600 ./qa-artifacts/env.sh
```

## Step 3: Execute live checks, capture 2x screenshots, and verify receipts

Run every documented step literally as a cold user inside each pod, recording exact **Docs say X -> Live returned Y** diffs. Each fenced block starts by loading `./qa-artifacts/env.sh` (`. ./qa-artifacts/env.sh`, POSIX-compatible with `source ./qa-artifacts/env.sh` in bash/zsh):

### Pods 1-4 (CLI, API, Agent Discovery, Links)

```sh
. ./qa-artifacts/env.sh

# Pod 1: Cold-user quickstart & CLI check (encrypted foreground exec, up to 45s)
ctcli sandbox exec "$POD1" --env "TARGET_URL=$TARGET_URL" -- sh -c '
  set -e
  python3 -c "import os, urllib.request; print(urllib.request.urlopen(os.environ[\"TARGET_URL\"]).status)"
  # Run the exact documented installer / CLI commands here and capture stdout, stderr, exit code
'

# Pod 2: API & OpenAPI parity check
ctcli sandbox exec "$POD2" --env "TARGET_URL=$TARGET_URL" -- python3 -c '
import os, urllib.request
base = os.environ["TARGET_URL"].rstrip("/")
for path in ["/openapi.json", "/v1/profiles"]:
    try:
        with urllib.request.urlopen(base + path, timeout=15) as r:
            print(path, r.status, len(r.read()))
    except Exception as e:
        print(path, "ERR", e)
'

# Pod 3: Agent discovery files & cross-surface link check
ctcli sandbox exec "$POD3" --env "TARGET_URL=$TARGET_URL" -- python3 -c '
import os, urllib.request
base = os.environ["TARGET_URL"].rstrip("/")
for path in ["/llms.txt", "/agents.md", "/skill.md", "/agent.txt", "/get-started.md"]:
    try:
        with urllib.request.urlopen(base + path, timeout=15) as r:
            body = r.read().decode("utf-8", "replace")
            print(path, r.status, len(body.splitlines()), "lines")
    except Exception as e:
        print(path, "ERR", e)
'

# Pod 4: Sitemap (/sitemap-index.xml with /sitemap.xml fallback), redirects, and internal link crawler
ctcli sandbox exec "$POD4" --env "TARGET_URL=$TARGET_URL" -- python3 -c '
import os, re, urllib.error, urllib.request
base = os.environ["TARGET_URL"].rstrip("/")
for path in ["/sitemap-index.xml", "/sitemap.xml"]:
    try:
        with urllib.request.urlopen(base + path, timeout=15) as r:
            xml = r.read().decode("utf-8", "replace")
            print(path, r.status, "bytes:", len(xml), "urls:", len(re.findall(r"<loc>([^<]+)</loc>", xml)))
            break
    except urllib.error.HTTPError as e:
        print(path, "HTTP", e.code)
    except Exception as e:
        print(path, "ERR", e)
else:
    print("sitemap: none found")
'
```

Note: default Cathedral confidential sandbox images ship with `python3` and `sh` (not `curl` or `jq`), so use `python3` stdlib for HTTP/JSON checks or install required tools inside the pod first. For checks taking longer than 45 seconds (such as installing Playwright or crawling hundreds of pages), `POST /v1/sandboxes/{id}/execs` (up to `14400` seconds) is available, **but background commands are not encrypted to the guest** (they travel through Cathedral's API in plaintext). Use background `execs` **only** for strictly public work (such as installing Playwright or crawling public pages), and **never** pass `TARGET_API_KEY` or any confidential secret on that path.

### Pod 5 (2x visual browser check & screenshot download)

Inside `POD5` (`sealed-4x8`, `$0.02/hr`), capture 2x device-scale screenshots at desktop (`1440x900`) and mobile (`390x844`) viewports, log any browser console errors, failed network requests, horizontal overflow (`scrollWidth > clientWidth`), or mid-word table splits, then download the PNGs to inspect visually:

```sh
. ./qa-artifacts/env.sh
ctcli sandbox download "$POD5" /work/desktop-2x.png -o ./qa-artifacts/desktop-2x.png
ctcli sandbox download "$POD5" /work/mobile-2x.png -o ./qa-artifacts/mobile-2x.png
```

Inspect every downloaded screenshot directly before marking visual QA as PASS.

### Offline cryptographic receipt verification

Before deleting the pods, download each pod's signed evidence and verify AMD SEV-SNP attestation and Ed25519 receipts offline:

```sh
. ./qa-artifacts/env.sh
curl -fsSL https://cathedral.computer/customer-receipt-trusted-keys.json -o ./qa-artifacts/trusted-keys.json
curl -fsSL https://cathedral.computer/approved-measurements.json -o ./qa-artifacts/approved.json

for SBX in $SBX_IDS; do
  ctcli sandbox evidence "$SBX" -o "./qa-artifacts/evidence-${SBX}.json"
  ctcli receipt verify \
    --bundle "./qa-artifacts/evidence-${SBX}.json" \
    --trusted-keys-file ./qa-artifacts/trusted-keys.json \
    --approved-list ./qa-artifacts/approved.json \
    --sandbox "$SBX"
done
```

Every pod must answer `PASS` (exit 0). You can also drop any evidence file into the zero-trust browser verifier at https://cathedral.computer/verify/.

## Step 4: Clean up, print settled cost, and emit the QA Scorecard

Run this explicit cleanup block at the end of every swarm (and `--lifetime 1800` guarantees automatic expiry after 30 minutes if a session exits early):

```sh
. ./qa-artifacts/env.sh
ctcli sandbox delete --label "job=$QA_JOB" --yes --wait
ctcli sandbox list --label "job=$QA_JOB"
ctcli sandbox usage --label "job=$QA_JOB" --group-by sandbox_id
```

1. Delete every sandbox with `ctcli sandbox delete --label "job=$QA_JOB" --yes --wait`.
2. Confirm zero running leftovers with `ctcli sandbox list --label "job=$QA_JOB"`.
3. Print the settled compute bill with `ctcli sandbox usage --label "job=$QA_JOB" --group-by sandbox_id`.

Return a concise, prioritized report in this exact format:

```markdown
# Docs vs Live Reality QA Scorecard - <TARGET_URL>

- **Date (UTC):** YYYY-MM-DD
- **Pods run:** 5 (`sealed-2x4` x4, `sealed-4x8` x1) · **Leftover sandboxes:** 0
- **Receipt verification:** 5/5 PASS (offline AMD SEV-SNP + Ed25519)
- **Settled compute cost:** $0.00XX USD

## Findings (Prioritized)

| Severity | Pod | Surface | Docs say | Live returned | Recommended fix |
| --- | --- | --- | --- | --- | --- |
| P0 | Pod 2 | `POST /v1/...` | ... | ... | ... |
| P1 | Pod 1 | Quickstart Step 1 | ... | ... | ... |
| P2 | Pod 5 | `/docs/...` mobile | ... | ... | ... |

## Patch Plan
1. ...
2. ...
```

## Severity rubric

- **P0 (Blocker):** Broken copy-paste command (`exit != 0`), wrong auth/security default, `404`/`405`/`5xx` on a documented endpoint, leaked secret or internal identifier, or fabricated package/URL.
- **P1 (High):** Undocumented live endpoint/flag, stale rate/limit, missing `PATH` or dependency requirement on clean Linux, broken redirect, or missing error disclosure.
- **P2 (Polish):** Visual overflow, mid-word code/table wrapping, stale screenshot, or minor prose drift.
