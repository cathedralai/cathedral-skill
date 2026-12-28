# Cathedral Agent Skills

Official multi-skill pack for [Cathedral](https://cathedral.computer) confidential sandboxes on AMD SEV-SNP: hardware-encrypted Linux sandboxes, computer-use desktops with live browser viewing, offline cryptographic receipt verification, confidential web app deploys, and parallel Docs-vs-Reality QA swarms at **$0.0025 per GiB-hour** ($0.01/hr for 2 vCPU / 4 GiB, billed by the second, 50 GiB disk included).

Works across **18+ coding agents** (Claude Code, Cursor, Codex, Antigravity, Windsurf, GitHub Copilot, Gemini CLI, OpenCode) via [`skills.sh`](https://skills.sh).

## Install

Install all Cathedral skills in one command:

```sh
npx skills add cathedralai/cathedral-skill
```

Install a single focused skill:

```sh
npx skills add cathedralai/cathedral-skill --skill cathedral-sandbox
npx skills add cathedralai/cathedral-skill --skill cathedral-computer-use
npx skills add cathedralai/cathedral-skill --skill cathedral-verify
npx skills add cathedralai/cathedral-skill --skill cathedral-deploy
npx skills add cathedralai/cathedral-skill --skill cathedral-qa-swarm
```

Direct fetch (no Node required):

```sh
for root in \
  ~/.claude/skills \
  ~/.agents/skills \
  ~/.cursor/skills \
  ~/.gemini/config/skills; do
  mkdir -p "$root/cathedral" "$root/cathedral-qa-swarm"
  curl -fsSL https://cathedral.computer/skill.md \
    -o "$root/cathedral/SKILL.md"
  curl -fsSL https://raw.githubusercontent.com/cathedralai/cathedral-skill/main/skills/cathedral-qa-swarm/SKILL.md \
    -o "$root/cathedral-qa-swarm/SKILL.md"
done
```

For a single repository, place files under `.claude/skills/<skill-name>/SKILL.md`.

## Included skills

| Skill | Path | What it covers |
| --- | --- | --- |
| `cathedral` | [`skills/cathedral/SKILL.md`](skills/cathedral/SKILL.md) | Complete Cathedral workflow: CLI install (`ctcli 0.7.0` / `cathedral`), device login, sandboxes, files, disk snapshots & forks, offline verification, integrations (Harbor, Verifiers, Cua, MCP, E2B), GitHub Actions CI, Workers, VMs (mirrors https://cathedral.computer/skill.md with #1417 trial copy) |
| `cathedral-sandbox` | [`skills/cathedral-sandbox/SKILL.md`](skills/cathedral-sandbox/SKILL.md) | Confidential Linux sandbox lifecycle: create, encrypted exec, files, pause/resume, disk snapshots & forks, batch fan-out (1 to 1,000), cleanup & usage |
| `cathedral-computer-use` | [`skills/cathedral-computer-use/SKILL.md`](skills/cathedral-computer-use/SKILL.md) | Confidential Linux desktops with Chromium, terminal, live browser viewer (VNC), `step` or `xdotool` + `shot` input, and receipt boundaries |
| `cathedral-verify` | [`skills/cathedral-verify/SKILL.md`](skills/cathedral-verify/SKILL.md) | Offline AMD SEV-SNP verification: ARK/ASK/VCEK chain, `--approved-list`, `--min-tcb` floor, Ed25519 guest and platform receipt chains |
| `cathedral-deploy` | [`skills/cathedral-deploy/SKILL.md`](skills/cathedral-deploy/SKILL.md) | Confidential web app deploys (`cathedral deploy` / `ctcli deploy` / `PUT /deploy/zip`), supervisor logs, versioned releases, HTTPS port links |
| `cathedral-qa-swarm` | [`skills/cathedral-qa-swarm/SKILL.md`](skills/cathedral-qa-swarm/SKILL.md) | 5-pod live "Docs vs Reality" QA swarm on any website, docs site, CLI, REST API, or agent surface in parallel `$0.01/hr` sandboxes, with 2x visual screenshots, offline receipt verification, cleanup, and a prioritized scorecard |

Top-level overview skill: [`SKILL.md`](SKILL.md).

## CLI naming (`cathedral` and `ctcli`)

The official installers (`curl -fsSL https://cathedral.computer/install.sh | sh` and `irm https://cathedral.computer/install.ps1 | iex`) install `ctcli 0.7.0`, which exposes both `cathedral` and `ctcli` pointing to the same CLI entrypoint (`ctcli.main:run`). Commands are identical under either name (for example, `cathedral sandbox create` / `ctcli sandbox create`, `cathedral receipt verify` / `ctcli receipt verify`, `cathedral deploy` / `ctcli deploy`).

```sh
curl -fsSL https://cathedral.computer/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
ctcli --version
```

## Pricing

Flat **$0.0025 per GiB-hour** across every size, billed by the second, unused prepaid hold refunded on delete, 50 GiB disk included:

| Template | vCPU | RAM | Disk | Hourly rate |
| --- | ---: | ---: | ---: | ---: |
| `sealed-1x2` | 1 | 2 GiB | 50 GiB | $0.005 |
| `sealed-2x4` (default) | 2 | 4 GiB | 50 GiB | $0.01 |
| `sealed-4x8` | 4 | 8 GiB | 50 GiB | $0.02 |
| `sealed-6x12` | 6 | 12 GiB | 50 GiB | $0.03 |
| `sealed-8x16` | 8 | 16 GiB | 50 GiB | $0.04 |
| `sealed-12x24` | 12 | 24 GiB | 50 GiB | $0.06 |

New verified personal accounts get 1 hour free on sign-in (1 per account, offline 4 vCPU / 8 GiB desktop, subject to daily capacity). New accounts do not include free signup credit. Prepaid USD credit starts at $5 (500 hours on a 2 vCPU sandbox at $0.01/hr, or 250 hours on a 4 vCPU desktop at $0.02/hr), added by a person in [Console Billing](https://cathedral.computer/console/?view=billing). An agent cannot pay.

Live catalog and pricing: https://cathedral.computer/v1/profiles

## Agent front-door resources

- Executable onboarding playbook: https://cathedral.computer/get-started.md
- Full agent guide: https://cathedral.computer/llms.txt (alias https://cathedral.computer/agent.txt)
- Short HTTPS agent contract: https://cathedral.computer/agents.md
- OpenAPI spec: https://cathedral.computer/openapi.json
- Docs: https://cathedral.computer/docs/
- Offline browser receipt verifier: https://cathedral.computer/verify/
- What confidential covers: https://cathedral.computer/docs/sandboxes/what-cathedral-can-see/
