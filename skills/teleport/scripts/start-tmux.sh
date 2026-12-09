#!/bin/bash
# Start Claude Code in tmux session "claude" as the box user.
#   resume-id.txt holds a session id  -> resume that session (its log is under ~/.claude/projects/-workspace-home/)
#   else a session already lives here -> continue the most recent one (the sandbox was re-made on the same workspace)
#   else                              -> start fresh
# first-prompt.txt is the first message in every case.
# With a full Claude sign-in in this workspace (sign-in.sh), the session starts with Remote Control, so it shows
# in the Claude app under the name in app-name.txt. The sealed setup token is then left out of the environment:
# it is inference only, and while it is set Remote Control refuses to start.
cd /workspace/home
RESUME=""
ID="$(tr -dc 'a-f0-9-' < resume-id.txt 2>/dev/null)"
if [ ${#ID} -eq 36 ] && [ -f ".claude/projects/-workspace-home/$ID.jsonl" ]; then
  RESUME="--resume $ID"
elif ls .claude/projects/-workspace-home/*.jsonl >/dev/null 2>&1; then
  RESUME="--continue"
fi
if [ -s .claude/.credentials.json ]; then
  NAME="$(tr -dc 'A-Za-z0-9 ._-' < app-name.txt 2>/dev/null)"; NAME="${NAME:-Cathedral sandbox}"
  tmux has-session -t claude 2>/dev/null || tmux new-session -d -s claude -x 200 -y 50 \
    "export HOME=/workspace/home; [ -r /run/secrets/github_token ] && export GH_TOKEN=\"\$(cat /run/secrets/github_token)\"; cd /workspace/home; claude --dangerously-skip-permissions $RESUME --remote-control \"$NAME\" \"\$(cat /workspace/home/first-prompt.txt)\"; echo CLAUDE_EXITED \$?; sleep 86400"
elif [ -r /run/secrets/claude_oauth_token ]; then
  tmux has-session -t claude 2>/dev/null || tmux new-session -d -s claude -x 200 -y 50 \
    "bash /workspace/home/box-start.sh claude --dangerously-skip-permissions $RESUME \"\$(cat /workspace/home/first-prompt.txt)\"; echo CLAUDE_EXITED \$?; sleep 86400"
else
  echo "no Claude sign-in and no sealed token: run sign-in.sh on your own machine first"; exit 1
fi
tmux ls
