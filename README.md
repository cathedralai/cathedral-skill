# Cathedral Agent Skills

Official multi-skill pack for [Cathedral](https://cathedral.computer) confidential sandboxes on AMD SEV-SNP: hardware-encrypted Linux sandboxes, 60fps computer-use desktops, offline cryptographic receipt verification, and confidential web app deploys at **$0.0025 per GiB-hour** ($0.01/hr for 2 vCPU / 4 GiB, billed by the second, 50 GiB free disk).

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
```

Direct fetch (no Node required):

```sh
mkdir -p ~/.claude/skills/cathedral
curl -fsSL https://cathedral.computer/skill.md -o ~/.claude/skills/cathedral/SKILL.md
```

## Included skills

| Skill | Path | What it covers |
|---|---|---|
| `cathedral` | [`skills/cathedral/SKILL.md`](skills/cathedral/SKILL.md) | Complete Cathedral workflow: CLI install, device login, sandboxes, files, snapshots & forks, offline verification, Harbor evals, confidential CI |
| `cathedral-sandbox` | [`skills/cathedral-sandbox/SKILL.md`](skills/cathedral-sandbox/SKILL.md) | Confidential Linux sandbox lifecycle: create, encrypted exec, files, sleep/wake, live-RAM forks, batch fan-out (1 to 1,000), cleanup & usage |
| `cathedral-computer-use` | [`skills/cathedral-computer-use/SKILL.md`](skills/cathedral-computer-use/SKILL.md) | 60fps H.264 + Opus confidential Linux desktops, Chromium automation, one-call `step` input+screenshot, live viewer links, receipt boundaries |
| `cathedral-verify` | [`skills/cathedral-verify/SKILL.md`](skills/cathedral-verify/SKILL.md) | Offline AMD SEV-SNP verification: ARK/ASK/VCEK chain, `--approved-list`, `--min-tcb` floor, Ed25519 guest and platform receipt chains |
| `cathedral-deploy` | [`skills/cathedral-deploy/SKILL.md`](skills/cathedral-deploy/SKILL.md) | Confidential web app deploys (`cathedral deploy` / `ctcli deploy` / `PUT /deploy/zip`), supervisor logs, versioned releases, HTTPS port links |

Top-level overview skill: [`SKILL.md`](SKILL.md).

## CLI naming (`cathedral` and `ctcli`)

The canonical CLI command is `cathedral`. The current official installers (`curl -fsSL https://cathedral.computer/install.sh | sh` and `irm https://cathedral.computer/install.ps1 | iex`) install `ctcli` (`0.6.6`), which remains a fully supported backward-compatible alias. Every skill documents both canonical `cathedral` commands and their `ctcli` equivalents.

## Pricing

Flat **$0.0025 per GiB-hour** across every size, billed by the second, unused prepaid hold refunded on delete, 50 GiB disk included:

| Template | vCPU | RAM | Disk | Hourly rate |
|---|---:|---:|---:|---:|
| `sealed-1x2` | 1 | 2 GiB | 50 GiB | $0.005 |
| `sealed-2x4` (default) | 2 | 4 GiB | 50 GiB | $0.01 |
| `sealed-4x8` | 4 | 8 GiB | 50 GiB | $0.02 |
| `sealed-8x16` | 8 | 16 GiB | 50 GiB | $0.04 |

Live catalog and pricing: https://cathedral.computer/v1/profiles

## Agent front-door resources

- Executable onboarding playbook: https://cathedral.computer/get-started.md
- Crisp routing index: https://cathedral.computer/llms.txt (alias https://cathedral.computer/agent.txt)
- Prompt library: https://cathedral.computer/prompts.md
- Complete HTTPS/curl API contract: https://cathedral.computer/docs/api-contract.md
- Agent Skills Discovery 0.2.0 manifest: https://cathedral.computer/.well-known/agent-skills/index.json
- Canonical taxonomy & CLI alias map: https://cathedral.computer/docs/taxonomy.json
- Zero-auth agent feedback API: https://cathedral.computer/feedback.md (`POST https://cathedral.computer/api/feedback/agent`)
- What confidential covers: https://cathedral.computer/docs/sandboxes/what-cathedral-can-see/
