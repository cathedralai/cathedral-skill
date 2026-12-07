---
name: teleport
description: Move this Claude Code setup (session, memory, skills, CLAUDE.md, pushed repos, and only the keys you name) onto a live sealed Cathedral sandbox and get a link back. Use for /teleport, "teleport this session", "move me to a Cathedral sandbox", "keep this running in the cloud", or when the user wants their agent to keep working off their own machine.
argument-hint: "[workspace] [--keys a,b] [--sandbox ID] [--standby]"
---

# Teleport

Move this session into a sealed Cathedral sandbox and continue it there, then hand the user a link. The box copy resumes the same session from its log. Everything is sealed on this machine to an attested guest after its measurement is checked; Cathedral's API, edge and broker see sizes and timing only.

Arguments: `$ARGUMENTS`.
- First word: the workspace name (default `claude-` plus the project folder name). Files under `/workspace` can survive a re-make on the same workspace.
- `--keys a,b`: key files to send, by path or by name in `~/.ssh`. Each is sealed as its own secret and placed at the same path under the box home, mode 600, in memory only. **No key travels unless it is named here. There is no "all".**
- `--sandbox ID`: finish the setup on a sandbox that already exists.
- `--standby`: the box copy waits and this session keeps the work. Default is a takeover.

This session's id: `${CLAUDE_SESSION_ID}`. If that is not a UUID, take the id from the scratchpad path in your system prompt.

## Needs

- `ctcli`, signed in by the user: `curl -fsSL https://cathedral.computer/install.sh | sh`, then `ctcli login` (the user approves a budget on the page it opens). Both are the user's to do.
- A way for the box to use Claude, from the user's own account. Either:
  - a token from `claude setup-token`, in a file (mode 600) passed as `--claude-token-file`, or in `CLAUDE_CODE_OAUTH_TOKEN`; or
  - nothing: the box is set up and waits, and the user runs `sign-in.sh` (below) to sign in with their own account.
  Never ask the user to paste a token or a code into the chat. It goes in a file or into `sign-in.sh`, never through you.
- `gh` signed in, only if repos should be cloned in the box.

## Steps

1. **Check first.** Run the script with `--dry-run` and the same arguments. It prints what travels, what does not, and every repo with uncommitted or unpushed work. Show the user that list. If repos are not pushed, offer to commit and push them on a feature branch (never the default branch); uncommitted files do not travel.
2. **One writer.** For a takeover: list this session's scheduled loops (exact prompts and intervals), watchers and background agents in your reply, so the list is in the log the box copy reads. Then stop them here. For `--standby`, stop nothing.
3. **Run it** in the background (5 to 10 minutes; the log moves at about half a MiB a second):

   ```sh
   python3 -u "${CLAUDE_SKILL_DIR}/scripts/teleport.py" WORKSPACE --session-id ID \
     [--keys a,b] [--sandbox ID] [--standby] [--claude-token-file F] [--repo owner/name@branch ...]
   ```

   If the user keeps secrets in a folder of their own (a credentials or tokens folder), pass it with `--secrets-dir DIR`: every value in it, subfolders included, is stripped from the copies and nothing in it is sent. `--help` lists the rest (`--template`, `--max-spend-usd`, default 5, `--no-skills`, `--no-github`).
4. **Read the output before you say anything.** With a Claude token these three lines must be there: `measurement on the list: True`, `checksum matches: True`, `box session answered: True`. If one is missing, say which and what the script printed, and do not call the session moved. A line starting `STOP:` is the reason and the fix.
5. **Report**, short: box id, workspace, when it ends, the spend cap, how many secrets were stripped (counts only), the keys placed (names, never values), what did not travel, and how to talk to it. **End with the link**: the `LINK` line, then the Claude app line if there is one.
6. **After a takeover, stand down.** Do no more work on the moved task here. Delete nothing the user did not ask you to.

## The link

- `LINK https://cathedral.computer/console/?sandbox=ID&tab=shell` opens the sandbox's Shell tab, a real terminal. There: `su agent -c 'tmux attach -t claude'` shows the running session (detach with Ctrl-b then d). The Shell tab needs "Send unencrypted": what is typed there passes Cathedral's API as plain text. Say so.
- The Claude app link (Remote Control) appears once the user has signed in with their own account in that workspace. A setup token cannot do Remote Control. To sign in: the user runs `bash ${CLAUDE_SKILL_DIR}/scripts/sign-in.sh SANDBOX_ID` on their own machine. It opens the sign-in page, reads the code hidden, sends it sealed, and restarts the box session with app access. You never see or handle the code. The sign-in stays in the workspace.

## What travels and what does not

Travels by default: the session log, this project's memory folder, `~/.claude/skills`, `~/.claude/CLAUDE.md`, `~/CLAUDE.md` and the project's CLAUDE.md, and the pushed repos (the current folder's repo is added when its branch is pushed). Text copies are stripped of secret values (the ctcli key, the gh token, the Claude token, named keys, secret-named environment variables, common credential files) and of common token shapes. Files named like keys or credentials (`.env`, `*.pem`, `id_*`, `.credentials.json` and similar) are left out of folders, and the script names them.

Does not travel: uncommitted files and local clones, every key and credential not named in `--keys` (nothing from `~/.ssh` or any credentials folder unless named), cloud logins, scheduled loops, watchers and background agents, subagent transcripts.

Check after a run: `ctcli sandbox exec ID -- bash -lc 'ls -la /workspace/home/.ssh /workspace/home/keys 2>&1; for f in /workspace/home/.ssh/* /workspace/home/keys/*; do [ -e "$f" ] && stat -L -c "%a %n" "$f"; done'` lists only the keys that were named, each 600 (`ls` alone shows the link, 777).

## Limits

Read `references/limits.md` and tell the user the ones that matter: a sandbox lives 24 hours at most, a hotel restart ends its rooms, the workspace is best effort so work that matters must be pushed, a log over 256 MiB packed cannot go, and `/run/secrets` is readable by every process in the box.
