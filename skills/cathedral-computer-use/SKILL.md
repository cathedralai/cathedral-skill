---
name: cathedral-computer-use
description: Drive confidential Linux desktop sandboxes with Chromium, terminal, live browser viewing, and signed exec receipts on Cathedral AMD SEV-SNP machines. Use when an AI agent needs a graphical browser or desktop environment with live viewing and auditable step receipts.
---

# Cathedral Computer-Use Desktops

Launch confidential Linux desktops (Chromium + terminal + live browser viewer over VNC) on AMD SEV-SNP machines (`"template": "desktop"`, default `sealed-4x8`, `$0.02/hr`). Every exec action (`step`, `xdotool`, `shot`) produces a guest room receipt signed by the attested guest key.

## When to use

- Run a computer-use or browser automation agent inside hardware-encrypted memory.
- Provide a live browser viewer URL for human observation or takeover (when enabled on the account).
- Produce cryptographic exec receipt chains for every automated GUI action.

## Workflow

1. Check `GET /v1/sandboxes/catalog` for the `desktop` entry in `agent_templates[]` (`"template": "desktop"`, `sealed-4x8`, `network: "internet"`, `required_hardware: "amd_sev_snp"`).
2. Create the desktop sandbox (one per create) with a job label (`labels: {"job": "cua-task"}`) and wait for `state: "running"`.
3. Check whether the one-call `step` helper is installed (present only on newer desktop images; older catalog desktop rooms do not include it yet):
   ```sh
   ctcli sandbox exec "$SBX" -- sh -c "command -v step"
   ```
4. If `step` is present, drive input and capture screenshots in one round trip:
   ```sh
   ctcli sandbox exec "$SBX" -- step --settle 300 -- mousemove 640 400 click 1
   ctcli sandbox exec "$SBX" -- step -- type --delay 20 "https://example.com"
   ctcli sandbox exec "$SBX" -- step -- key Return
   ```
   If `step` is missing, send two execs: `xdotool` (with `--env DISPLAY=:1`) and then `shot --b64`.
5. When human viewing is requested, read `/work/desktop.json` via `ctcli sandbox download "$SBX" /work/desktop.json -o desktop.json`. The viewer URL uses `https://<name>.trycloudflare.com/#p=<password>`; the picture leaves the room through Cloudflare's tunnel, which can see it.
6. Download evidence, verify offline, and delete the sandbox when finished.

Both `cathedral` and `ctcli` (`0.7.0`) execute the exact same commands above.

## Receipt boundary on desktops

- Every `step`, `shot`, and `xdotool` call sent through `exec` receives a guest room receipt hashing the argv command, request, and output (hashes only, not command text or screenshots).
- Human mouse and keyboard input inside the live viewer travels over VNC through the tunnel, not through `exec`, and is not receipted.
- Never claim a run is attested until offline verification exits `0` (`PASS`).

## Reference

- Full agent guide and desktop section: https://cathedral.computer/llms.txt
- Integrations (including `cua-runtime-cathedral`): https://cathedral.computer/docs/integrations/
- Trust boundary: https://cathedral.computer/docs/sandboxes/what-cathedral-can-see/
