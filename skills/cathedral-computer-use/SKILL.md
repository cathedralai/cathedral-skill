---
name: cathedral-computer-use
description: Drive confidential 60fps H.264 Linux desktop sandboxes with Chromium, terminal, and signed exec receipts on Cathedral AMD SEV-SNP machines. Use when an AI agent needs a graphical browser or desktop environment with live viewing and auditable step receipts.
---

# Cathedral Computer-Use Desktops

Launch confidential Linux desktops (Chromium + terminal + H.264 video + Opus audio) on AMD SEV-SNP machines. Every exec action (`step`, `xdotool`, `shot`) produces a guest room receipt signed by the attested guest key.

## When to use

- Run a computer-use or browser automation agent inside hardware-encrypted memory.
- Provide a live browser viewer URL for human takeover or observation.
- Produce cryptographic exec receipt chains for every automated GUI action.

## Workflow

1. Check `GET /v1/sandboxes/catalog` for the `desktop` entry in `agent_templates[]` (`"template": "desktop"`, `sealed-4x8`, `network: "internet"`, `required_hardware: "amd_sev_snp"`).
2. Create the desktop sandbox (one per create) with a job label (`labels: {"job": "cua-task"}`) and wait for `state: "running"`.
3. Check whether the one-call `step` helper is installed:
   ```sh
   ctcli sandbox exec "$SBX" -- sh -c "command -v step"
   ```
4. Drive input and capture screenshots in one round trip with `step` (or two execs `xdotool` + `shot --b64` on older desktop images):
   ```sh
   ctcli sandbox exec "$SBX" -- step --settle 300 -- mousemove 640 400 click 1
   ctcli sandbox exec "$SBX" -- step -- type --delay 20 "https://example.com"
   ctcli sandbox exec "$SBX" -- step -- key Return
   ```
5. When human viewing is requested, read `/work/desktop.json` via `ctcli sandbox download "$SBX" /work/desktop.json -o desktop.json`.
6. Download evidence, verify offline, and delete the sandbox when finished.

## Receipt boundary on desktops

- Every `step`, `shot`, and `xdotool` call sent through `exec` receives a guest room receipt hashing the argv command, request, and output.
- Human mouse and keyboard input inside the live viewer does not go through `exec` and is not receipted.
- Never claim a run is attested until offline verification exits `0` (`PASS`).

## Reference

- Full desktop API details: https://cathedral.computer/docs/api-contract.md
- Prompt templates: https://cathedral.computer/prompts.md
- Report friction (zero auth): https://cathedral.computer/feedback.md
