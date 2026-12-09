#!/bin/bash
# Sign the box in to Claude with your own account, then (re)start the box session with Claude app access.
# Run it on your own machine: bash sign-in.sh SANDBOX_ID
# One run: a fresh sign-in starts in the box, its link opens in your browser, you paste the code here.
# The code is read hidden, written to a private temp file, sent sealed to the attested guest as standard input,
# and deleted. It is never printed, never stored, never on a command line. The sign-in stays in the workspace.
set -u
SID="${1:?usage: sign-in.sh SANDBOX_ID}"
case "$SID" in *[!a-f0-9-]*) echo "not a sandbox id: $SID"; exit 1 ;; esac
box() { ctcli --plain sandbox exec "$SID" -- su agent -c "$1"; }
tmp=""
cleanup() {
  [ -n "$tmp" ] && rm -f "$tmp"
  # The transcript may hold the echoed code: remove it and the login session on every exit.
  box "tmux kill-session -t login 2>/dev/null; rm -f /workspace/home/login.typescript" >/dev/null 2>&1
}
trap cleanup EXIT
BEFORE="$(box "stat -c %Y /workspace/home/.claude/.credentials.json 2>/dev/null || echo 0" 2>/dev/null | tail -1 | tr -dc 0-9)"

echo "1/4  Starting a fresh sign-in in sandbox ${SID:0:8} (about 15 seconds)..."
URL="$(box "export HOME=/workspace/home; cd \$HOME; tmux kill-session -t login 2>/dev/null; rm -f login.typescript; tmux new-session -d -s login -x 300 -y 50 'env -u CLAUDE_CODE_OAUTH_TOKEN script -qfc \"claude auth login\" /workspace/home/login.typescript; echo LOGIN_EXITED; sleep 3600'; sleep 10; grep -ao 'https://claude.ai/oauth/authorize?[^[:space:][:cntrl:]]*' login.typescript | tail -1" 2>/dev/null \
  | grep -o 'https://claude.ai/oauth/authorize?[^[:space:]]*' | tail -1)"
if [ -z "$URL" ]; then echo "No sign-in link came back from the box. Nothing was changed. Run this again."; exit 1; fi
echo "2/4  Open this page and sign in with your own Claude account:"
echo "     $URL"
for o in open xdg-open wslview; do command -v "$o" >/dev/null 2>&1 && { "$o" "$URL" >/dev/null 2>&1 & break; }; done
echo "     Approve, press the copy button on the code page, then come back here."
printf '3/4  Paste the code and press Enter (nothing shows while you paste): '
IFS= read -rs code; echo
code="${code#$'\e[200~'}"; code="${code%$'\e[201~'}"
code="$(printf %s "$code" | tr -d '[:space:]')"
case "$code" in ""|http*) echo "That is not a code. Nothing was sent. Run this again."; unset code; exit 1 ;; esac
tmp="$(mktemp)"; chmod 600 "$tmp"
printf '%s' "$code" > "$tmp"; unset code
echo "     Sending it sealed to the box..."
RESULT="$(ctcli --plain sandbox exec --stdin-file "$tmp" "$SID" -- su agent -c 'export HOME=/workspace/home; tmux load-buffer -b code - && tmux paste-buffer -d -b code -t login; tmux send-keys -t login Enter; sleep 8; test "$(stat -c %Y $HOME/.claude/.credentials.json 2>/dev/null || echo 0)" -gt '"${BEFORE:-0}"' && echo SIGNED_IN || echo NOT_SIGNED_IN' 2>/dev/null | tail -1)"
rm -f "$tmp"
case "$RESULT" in
  *NOT_SIGNED_IN*) echo "     The box did not accept it. Run this again: each run makes a fresh link and needs a fresh code."; exit 1 ;;
  *SIGNED_IN*)     echo "     Signed in." ;;
  *)               echo "     No clear answer from the box. Run this again."; exit 1 ;;
esac
echo "4/4  Restarting the box session with Claude app access..."
box "tmux kill-session -t claude 2>/dev/null; bash /workspace/home/start-tmux.sh >/dev/null" >/dev/null 2>&1
for _ in 1 2 3 4 5 6 7 8; do
  sleep 10
  LINK="$(box "tmux capture-pane -p -J -S -200 -t claude" 2>/dev/null | grep -o 'https://claude.ai/code/[^[:space:]]*' | tail -1)"
  [ -n "$LINK" ] && break
done
if [ -n "$LINK" ]; then echo "     Claude app: $LINK"; else echo "     Started. Open the Claude app: the session is listed under Remote Control."; fi
