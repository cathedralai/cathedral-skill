---
name: cathedral-deploy
description: Package and deploy static, Node, or Python web apps into Cathedral AMD SEV-SNP confidential sandboxes with supervisor logs, versioned releases, and HTTPS port preview links. Use when shipping confidential preview apps or internal tools.
---

# Cathedral Confidential App Deploys

Deploy web apps directly into AMD SEV-SNP sandboxes with `PUT /v1/sandboxes/{id}/deploy/zip` (or `cathedral deploy` / `ctcli deploy`). Cathedral unpacks each release into `/workspace/releases/vN`, runs install and start commands under a restarting supervisor, and exposes an HTTPS preview link (`https://<port>-<id>.cathedralusercontent.com/`).

The zip, install/start commands, status, and logs pass through Cathedral's API in plaintext (not end-to-end encrypted to the guest).

## When to use

- Publish a preview app, internal dashboard, or API service inside an AMD SEV-SNP sandbox.
- Inspect deployment logs, redeploy versioned releases (`v1`, `v2`, ...), and unpublish cleanly.

## Workflow

1. Create a confidential sandbox (for Node apps use `"image": "docker.io/library/node:22-bookworm"` with `sealed-2x4` or larger and `network: "allowlist"`, `egress_allowlist: ["registry.npmjs.org"]`; static and Python apps work on the default image).
2. Zip the app directory cleanly (excluding `.git`, `node_modules`, and `.env*`, 16 MB or less):
   ```sh
   zip -qr app.zip . -x ".git/*" "node_modules/*" ".env*"
   ```
3. Deploy via CLI (`cathedral` and `ctcli` are aliases) or HTTPS:
   ```sh
   cathedral deploy ./app --sandbox "$SBX" --port 8080
   ```
   Or over HTTPS:
   ```sh
   curl -sS -X PUT "https://cathedral.computer/v1/sandboxes/$SBX/deploy/zip?port=8080" \
     -H "Authorization: Bearer $CATHEDRAL_API_KEY" \
     -H "X-Cathedral-Unsealed: 1" \
     -H "Content-Type: application/zip" \
     --data-binary @app.zip
   ```
4. Check status and logs:
   - CLI: `cathedral deploy status "$SBX" --port 8080` and `cathedral deploy logs "$SBX" --lines 200`
   - HTTPS (include `X-Cathedral-Unsealed: 1` when plaintext opt-out is enforced): `GET /v1/sandboxes/{id}/deploy?port=8080` and `GET /v1/sandboxes/{id}/deploy/logs?lines=200`
5. Call a private preview URL with `X-Cathedral-Port-Token: $PORT_TOKEN` (never print or log the port token).
6. Renew port links before their 1-hour expiry (`POST /v1/sandboxes/{id}/ports/8080/renew` with `{"ttl_seconds": 3600}`), or unpublish with `DELETE /v1/sandboxes/{id}/ports/8080`.

## Rules

- Never place secrets in `--start` / `start` or `--install` / `install` (command text is recorded in the sandbox command log).
- Listen on `0.0.0.0:$PORT`.
- Delete the sandbox when the preview is no longer needed.

## Reference

- Deploy guide: https://cathedral.computer/docs/sandboxes/deploy.md
- Full agent guide: https://cathedral.computer/llms.txt
- Trust boundary: https://cathedral.computer/docs/sandboxes/what-cathedral-can-see/
