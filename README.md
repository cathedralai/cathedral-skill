# Cathedral Skills Pack

Agent skills for [Cathedral](https://cathedral.computer) confidential sandboxes: AMD SEV-SNP Linux rooms billed by the second (`$0.01/hr` for 2 vCPU / 4 GiB, 50 GiB disk included), driven from the command line with `ctcli` and verifiable offline with cryptographic receipts.

## Included skills

| Skill | File | What it does |
| --- | --- | --- |
| **`cathedral`** | [`skills/cathedral/SKILL.md`](skills/cathedral/SKILL.md) | Create and drive AMD SEV-SNP confidential sandboxes, run encrypted commands and file transfers, manage workspaces, snapshots, Harbor evals, Workers, and GitHub Actions CI with `ctcli` (synced byte-for-byte with https://cathedral.computer/skill.md). |
| **`cathedral-qa-swarm`** | [`skills/cathedral-qa-swarm/SKILL.md`](skills/cathedral-qa-swarm/SKILL.md) | Run a 5-pod live "Docs vs Reality" QA swarm on any website, docs site, CLI, REST API, or agent surface inside parallel `$0.01/hr` Cathedral sandboxes, capture 2x visual screenshots, verify receipts offline, clean up every sandbox, and output a prioritized scorecard + patch plan. |

## One-command install

Install **both** skills into Claude Code, Codex, Cursor, and Gemini/Antigravity in one command:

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

### Install a single skill (Claude Code personal)

Core Cathedral sandbox skill:

```sh
mkdir -p ~/.claude/skills/cathedral
curl -fsSL https://cathedral.computer/skill.md -o ~/.claude/skills/cathedral/SKILL.md
```

Cathedral 5-Pod QA Swarm skill:

```sh
mkdir -p ~/.claude/skills/cathedral-qa-swarm
curl -fsSL https://raw.githubusercontent.com/cathedralai/cathedral-skill/main/skills/cathedral-qa-swarm/SKILL.md \
  -o ~/.claude/skills/cathedral-qa-swarm/SKILL.md
```

For a single repository, place the files under `.claude/skills/cathedral/SKILL.md` and `.claude/skills/cathedral-qa-swarm/SKILL.md`.

## Install `ctcli`

```sh
curl -fsSL https://cathedral.computer/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
ctcli --version
```

## Price

$0.0025 per GiB-hour of memory at every size ($0.01/hr for 2 vCPU / 4 GiB, $0.02/hr for 4 vCPU / 8 GiB, first 50 GiB disk included), billed by the second. Live prices: https://cathedral.computer/v1/profiles

## More

- Full agent guide: https://cathedral.computer/llms.txt
- Short HTTPS agent contract: https://cathedral.computer/agents.md
- Docs: https://cathedral.computer/docs/
- Offline receipt verifier: https://cathedral.computer/verify/
- What confidential covers: https://cathedral.computer/docs/sandboxes/what-cathedral-can-see/
