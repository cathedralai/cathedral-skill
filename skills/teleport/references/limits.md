# Teleport: limits and how it works

Checked with ctcli 0.6.6 on the shared sealed pool. Recheck before you rely on a number.

## Limits

| Limit | What to do |
| --- | --- |
| A sandbox ends at most 24 hours after it was created. Create gives up to 23 hours; `ctcli sandbox extend ID --seconds 3600` adds the last hour and refuses anything past 24 | To keep going, run teleport again with the same workspace and no `--session-id`, at least 30 minutes before the end. The box session continues (`claude --continue`). About 5 minutes of downtime |
| A re-make right after a delete can answer 409 "workspace already in use" for about 40 s | The script waits and retries |
| A hotel restart ends or orphans every room on it, with no notice. Sealed commands then fail with "nothing proves the room is on this guest" | Run teleport again without `--sandbox` |
| A workspace is best effort on one hotel. It has come back empty after a re-make | Push anything that matters to GitHub. After a re-make, check `ls -la /workspace/home` |
| A session log over 256 MiB after packing cannot go | Start a fresh session with a handoff note instead |
| `/run/secrets/*` is readable by every process in the box | Name only keys the box agent should hold |
| Sealed secrets and placed keys last one boot | Run teleport again with the same `--keys` after a re-make |
| The Shell tab is not sealed: what is typed passes Cathedral's API as plain text | Never type a secret there |

## Who can see what

- In transit: a sealed upload, exec or secret is encrypted on your machine to a key in the checked guest. The API, edge and broker see sizes and timing.
- In use: guest memory is encrypted by the AMD chip (SEV-SNP).
- At rest: a workspace is on an encrypted disk whose key is made inside the guest. Keys sent with `--keys` are kept in memory (`/dev/shm/teleport-keys`, a memory filesystem), not on that disk.
- `--unsealed` commands (the tool install, long unpacks) carry no content of yours, only names of files already in the box.
- Not covered: Cathedral's API and broker can send commands of their own into a room (each one shows in the guest receipt chain), and Cathedral builds the guest image. So the box is protected from the host and the network path, not from Cathedral as operator. Full list: https://cathedral.computer/docs/sandboxes/what-cathedral-can-see/

## Your Claude account

The box runs Claude Code with your own account: a `claude setup-token` token sealed from your machine, or your own sign-in through `sign-in.sh`. Cathedral never sees, stores or passes your Claude credential, and there is no "sign in with Claude" button.

## Commands that work on a sealed sandbox

| Goal | Command |
| --- | --- |
| Short command (45 s, sealed) | `ctcli sandbox exec ID -- bash -lc '...'` |
| Long command | `ctcli sandbox exec ID --unsealed --timeout 1800 --detach -- bash -lc '... > /work/x.log 2>&1'` (no secrets in it) |
| Send a file | `ctcli sandbox upload ID local /work/name` (sealed, under `/work`, up to 256 MiB) |
| Seal a secret | `ctcli sandbox secret seal ID --evidence ev.json --name NAME --value-file F --expected-measurement HEX --send` |
| Extend | `ctcli sandbox extend ID --seconds 3600` |
| Delete | `ctcli sandbox delete ID --yes` |
| Workspaces | `ctcli sandbox workspaces list`, `ctcli sandbox workspaces delete NAME` |
