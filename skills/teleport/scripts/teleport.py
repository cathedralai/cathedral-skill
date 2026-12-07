#!/usr/bin/env python3
"""Teleport: move this Claude Code setup into a sealed Cathedral sandbox and get a link back.

What it does, in order:
  1. Lists what will travel and what will not, including repos with uncommitted or unpushed work.
  2. Makes a sealed sandbox on a named workspace (or finishes one with --sandbox).
  3. Installs git, gh, tmux, Node and Claude Code, and a non-root user whose home is in the workspace.
  4. Checks the guest's measurement against Cathedral's signed list. Nothing of yours is sent before this passes.
  5. Sends the session log, memory, skills and CLAUDE.md files, each sealed to that guest, with secrets
     stripped from the copies first.
  6. Seals your Claude token (if you gave one), a GitHub token, and only the keys you named with --keys.
  7. Clones your pushed repos and starts Claude Code in tmux, resuming the same session.
  8. Ends with the console link to the sandbox's Shell, and the Claude app link when the box is signed in.

Secret values are never printed and never put on a command line. Needs ctcli (signed in) and Python 3.9+.
"""
import argparse, glob, gzip, hashlib, io, json, os, re, shlex, shutil, socket, subprocess, sys, tarfile, time
import urllib.error, urllib.request, uuid

HERE = os.path.dirname(os.path.abspath(__file__))
PROFILE = os.path.expanduser(os.environ.get("CTCLI_CONFIG", "~/.config/cathedral/ctcli.json"))
SIGNED_LIST = "https://cathedral.computer/approved-measurements.signed.json"
MIN_CTCLI = (0, 6, 1)
MAX_LIFETIME = 82800      # create refuses more; extend can add up to 24 h from creation, never past it
MAX_SEALED_FILE = 256 << 20
MAX_KEY_FILE = 64 << 10
HOME = "/workspace/home"  # the box user's home; its Claude project folder is the slug below
SLUG = "-workspace-home"
USER = "agent"
KEYS_DIR = "/run/teleport-keys"  # memory only: keys are gone when the sandbox ends, never on the workspace disk
MARKER = "TELEPORT OK"
UA = "cathedral-teleport/1"

# Token shapes stripped from every copy even when the value is not stored on this machine.
# Narrow on purpose: a broad "long string" rule would corrupt images and signatures in the log and break the resume.
TOKEN_PATTERNS = [
    ("anthropic", rb"sk-ant-[A-Za-z0-9_\-]{20,}"),
    ("telegram_bot", rb"(?<![0-9])[0-9]{8,10}:[A-Za-z0-9_\-]{35}(?![A-Za-z0-9_\-])"),
    ("github", rb"gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}"),
    ("sk_key", rb"sk-(?:proj-)?[A-Za-z0-9_\-]{32,}"),
    ("cathedral", rb"(?<![A-Za-z0-9])c(?:at|b|bg|bo|br|g)_[A-Za-z0-9_\-]{30,}"),
    ("aws", rb"AKIA[0-9A-Z]{16}"),
    ("slack", rb"xox[abprs]-[A-Za-z0-9\-]{10,}"),
    ("google", rb"AIza[0-9A-Za-z_\-]{35}"),
    ("private_key", rb"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----"),
]
_PATTERNS = [(n, re.compile(rx, re.S)) for n, rx in TOKEN_PATTERNS]

# Files that never travel inside memory, skills or notes folders, whatever they hold.
NEVER_SEND = re.compile(r"(^\.env(\..*)?$|\.(pem|key|p12|pfx|kdbx|keystore|jks)$|^id_(rsa|dsa|ecdsa|ed25519)(_sk)?$|"
                        r"^\.credentials\.json$|^credentials(\..*)?$|^\.netrc$|^\.git-credentials$|^\.npmrc$|^\.pypirc$)", re.I)
SKIP_DIRS = {".git", ".trash", "node_modules", "__pycache__", ".venv", "venv"}

# Places whose values are stripped from the copies if they exist. Nothing here is ever sent.
DEFAULT_SECRET_FILES = ["~/.aws/credentials", "~/.netrc", "~/.git-credentials", "~/.npmrc", "~/.pypirc",
                        "~/.docker/config.json", "~/.config/gh/hosts.yml"]
SECRET_ENV = re.compile(r"(TOKEN|SECRET|PASSWORD|PASSWD|API_KEY|APIKEY|PRIVATE|CREDENTIAL|AUTH)", re.I)

RESUMED = ("TELEPORT: this session was just moved from {host} into a sealed Cathedral sandbox. You are the same "
           "session with its full log. {writer} What changed: you run as user {user} in {home} on Debian. Paths from "
           "the old machine ({old_home}/...) do not exist here, except ~/.claude (memory and skills came with you). "
           "{rules}Repos are under ~/src; clone others with gh. GitHub works through GH_TOKEN when the owner sent one. "
           "{keys}Nothing else from the old machine is here: no other keys, cloud logins, browsers or desktop tools. "
           "Background agents, scheduled loops and watchers from before the move did not come with you. This sandbox "
           "lives at most 24 hours and only /workspace can survive a re-make, so commit and push as you go. {then}")
REMADE = ("TELEPORT: the sandbox under you was re-made on the same workspace (a sandbox lives at most 24 hours). "
          "Your files in {home} and this conversation should be intact: check with ls before you rely on them. "
          "Tools and sealed tokens are fresh. {keys}Everything that was running is gone: tmux sessions, background "
          "jobs, scheduled loops, anything outside /workspace. {then}")
FRESH = ("TELEPORT: you are a Claude Code session in a sealed Cathedral sandbox, started without a session log. "
         "Read {home}/CLAUDE.md and the memory folder if they exist. {writer} Repos are under ~/src; GitHub works "
         "through GH_TOKEN when the owner sent one. {keys}This sandbox lives at most 24 hours and only /workspace can "
         "survive a re-make, so commit and push as you go. {then}")
WRITER = {"takeover": "The copy on the old machine has stopped, so you are the only writer now.",
          "standby": "The copy on the old machine is still working and owns the open work: do not push, post or "
                     "run any loop until the user tells you here that the work has moved to you."}
# The marker is described, not quoted, so its literal text appears on the box screen only in the reply.
SAY_MARKER = "the two upper case words TELEPORT and OK with one space between them"
THEN = {"takeover": "First reply with one line that starts with " + SAY_MARKER + " and then states the last thing "
                    "the user asked for. Then re-create any loops you still need and continue the work.",
        "standby": "Reply with one line that starts with " + SAY_MARKER + " and then states the last thing the user "
                   "asked for, then wait."}


def die(msg):
    print("STOP:", msg, flush=True)
    sys.exit(1)


def say(*parts):
    print(*parts, flush=True)


def run(cmd, timeout=300):
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    text = "\n".join(l for l in (out.stdout + out.stderr).splitlines() if not l.startswith("ctcli:")).strip()
    return out.returncode, text


CTCLI = shutil.which("ctcli") or os.path.expanduser("~/.local/bin/ctcli")


def ctcli(*args, timeout=300):
    return run([CTCLI, "--plain", *args], timeout=timeout)


# ---------------------------------------------------------------------------------------------- what travels

def find_session(session_id):
    hits = glob.glob(os.path.expanduser(f"~/.claude/projects/*/{session_id}.jsonl"))
    if len(hits) != 1:
        die(f"expected one log for session {session_id} under ~/.claude/projects, found {len(hits)}")
    return hits[0]


def git(repo, *args):
    out = subprocess.run(["git", "-C", repo, *args], capture_output=True, text=True)
    return out.returncode, out.stdout.strip()


def repo_status(path):
    """For a git work tree: (owner/name@branch or None, list of problems). Problems are what will not travel."""
    rc, top = git(path, "rev-parse", "--show-toplevel")
    if rc != 0:
        return None, None, []
    problems = []
    _, dirty = git(top, "status", "--porcelain")
    if dirty:
        problems.append(f"{len(dirty.splitlines())} uncommitted files")
    _, branch = git(top, "rev-parse", "--abbrev-ref", "HEAD")
    rc, ahead = git(top, "rev-list", "--count", "@{upstream}..HEAD")
    if rc != 0:
        problems.append(f"branch {branch} is not pushed")
    elif ahead not in ("", "0"):
        problems.append(f"{ahead} commits not pushed")
    _, url = git(top, "remote", "get-url", "origin")
    m = re.search(r"github\.com[:/]([^/\s]+/[^/\s]+?)(?:\.git)?$", url or "")
    spec = f"{m.group(1)}@{branch}" if m and branch != "HEAD" and rc == 0 else None
    return top, spec, problems


def resolve_keys(items):
    """--keys entries: a file path, or a bare name looked up in ~/.ssh. Each one is one file; never a folder."""
    keys, seen = [], set()
    home = os.path.expanduser("~")
    for raw in items:
        for item in (p.strip() for p in raw.split(",")):
            if not item:
                continue
            if item in ("*", "all") or any(c in item for c in "*?["):
                die("--keys takes names or paths, one file each. There is no 'all': name every key you want sent.")
            path = os.path.expanduser(item)
            if "/" not in item and not os.path.exists(path):
                path = os.path.join(home, ".ssh", item)
            path = os.path.abspath(path)
            if not os.path.isfile(path):
                die(f"--keys {item}: no such file (a bare name is looked up in ~/.ssh)")
            if os.path.getsize(path) > MAX_KEY_FILE:
                die(f"--keys {item}: over 64 KiB, which is not a key file")
            base = os.path.basename(path)
            name = "key_" + re.sub(r"[^a-z0-9_]", "_", base.lower())[:56]
            if name in seen:
                die(f"--keys: two files would get the secret name {name}; rename one")
            seen.add(name)
            rel = os.path.relpath(path, home)
            box = f"{HOME}/{rel}" if not rel.startswith("..") else f"{HOME}/keys/{base}"
            keys.append({"local": path, "name": name, "box": box, "label": rel if not rel.startswith("..") else path})
    return keys


# ---------------------------------------------------------------------------------------------- secret stripping

UUID = r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
NOT_A_SECRET = re.compile(
    r"[A-Za-z0-9._%+-]+@[a-z0-9.-]+\.[a-z]{2,10}"            # an email address
    r"|[a-z][a-z0-9+.-]*://[^@\s]*"                          # a URL with no user:password part
    r"|(?:[a-z0-9-]{1,40}\.)+[a-z]{2,10}(?::\d+)?"           # a host name
    r"|" + UUID +                                            # an id. The log's own ids have this shape:
    r"|[A-Z][A-Z0-9_]*|[a-z]+(?:[_.-][a-z]+)*"               #   stripping one would break the resume
    r"|\d{4}-\d\d-\d\d[T ][\d:.+Z-]*")                      # a setting name, plain words, a timestamp
SF_DATALESS = 0x40000000  # macOS: an iCloud placeholder. Reading one blocks until it downloads.


def looks_like_a_secret(part):
    if not 20 <= len(part) <= 4096 or re.search(r"\s", part) or NOT_A_SECRET.fullmatch(part):
        return False
    return not (part.startswith(("/", "~")) and os.path.exists(os.path.expanduser(part)))


def secret_values(files, dirs, token_text):
    """Every secret-looking value in the given files and folders, secret-named environment variables, the ctcli
    key, the gh token and the Claude token, as bytes. Never printed. Returns {value: where it came from}."""
    values = {}
    paths = [os.path.expanduser(f) for f in files]
    for d in dirs:
        for root, _, names in os.walk(os.path.expanduser(d)):
            paths += [os.path.join(root, n) for n in names]
    for path in paths:
        try:
            st = os.lstat(path)
            if not os.path.isfile(path) or st.st_size > MAX_KEY_FILE or getattr(st, "st_flags", 0) & SF_DATALESS:
                continue
            text = open(path, "rb").read().decode("utf-8", "ignore")
        except OSError:
            continue
        for line in text.splitlines():
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            for part in (line, line.split("=", 1)[-1], line.split(":", 1)[-1]):
                part = part.strip().strip("\"',")
                if looks_like_a_secret(part):
                    values.setdefault(part.encode(), os.path.basename(path))
    for k, v in os.environ.items():
        if SECRET_ENV.search(k) and looks_like_a_secret(v.strip()):
            values.setdefault(v.strip().encode(), "environment " + k)
    for key in (os.environ.get("CTCLI_API_KEY"), profile_auth().get("api_key")):
        if key and len(key) >= 20:
            values.setdefault(key.encode(), "ctcli key")
    tok = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip() if shutil.which("gh") else ""
    if len(tok) >= 20:
        values.setdefault(tok.encode(), "gh auth token")
    if token_text and len(token_text) >= 20:
        values.setdefault(token_text.encode(), "Claude token")
    return values


class Scrubber:
    def __init__(self, values):
        self.values = values
        self.counts = {}
        self.sources = set()

    def _by_value(self, data):
        present = sorted((v for v in self.values if data.find(v) != -1), key=len, reverse=True)
        self.sources.update(self.values[v] for v in present)
        return re.compile(b"|".join(re.escape(v) for v in present)) if present else None

    def _line(self, line, rx):
        if rx:
            line, n = rx.subn(b"[redacted:stored_credential]", line)
            if n:
                self.counts["stored_credential"] = self.counts.get("stored_credential", 0) + n
        for name, prx in _PATTERNS:
            line, n = prx.subn(b"[redacted:" + name.encode() + b"]", line)
            if n:
                self.counts[name] = self.counts.get(name, 0) + n
        return line

    def blob(self, data):
        """A whole small text file. Binary files are passed through untouched (patterns would corrupt them)."""
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            return data
        return self._line(data, self._by_value(data))

    def log(self, src_path, out_gz):
        """Stream a gzip copy of the log with secrets stripped. Returns sha256 of the stripped log."""
        rx = self._by_value(open(src_path, "rb").read())
        digest = hashlib.sha256()
        fd = os.open(out_gz, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", compresslevel=6, mtime=0) as gz, \
                open(src_path, "rb") as src:
            for line in src:
                line = self._line(line, rx)
                digest.update(line)
                gz.write(line)
        return digest.hexdigest()


def pack_folder(local_dir, out_tgz, scrub, private_dirs=()):
    """tar.gz of a folder with key-like files left out and text files scrubbed. Returns (files, left out names).
    Links are followed (a skill can be a link to another folder), but never into ~/.ssh or a secrets folder,
    and never into a folder already packed (a link loop)."""
    n, left_out, seen = 0, [], set()
    private = [os.path.realpath(os.path.expanduser(d)) for d in ("~/.ssh", "~/.gnupg", "~/.aws", *private_dirs)]

    def is_private(p):
        rp = os.path.realpath(p)
        return any(rp == d or rp.startswith(d + os.sep) for d in private)
    fd = os.open(out_tgz, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as raw, tarfile.open(fileobj=raw, mode="w:gz") as tar:
        for root, dirs, files in os.walk(local_dir, followlinks=True):  # a skill can be a link to another folder
            real = os.path.realpath(root)
            if real in seen:
                dirs[:] = []
                continue
            seen.add(real)
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not is_private(os.path.join(root, d))]
            for f in files:
                p = os.path.join(root, f)
                rel = os.path.relpath(p, local_dir)
                if NEVER_SEND.search(f) or is_private(p):
                    left_out.append(rel)
                    continue
                try:
                    data = open(p, "rb").read()
                except OSError:
                    continue
                if len(data) <= 4 << 20:
                    data = scrub.blob(data)
                info = tarfile.TarInfo("./" + rel)
                info.size, info.mode, info.mtime = len(data), 0o755 if os.access(p, os.X_OK) else 0o644, int(time.time())
                tar.addfile(info, io.BytesIO(data))
                n += 1
    return n, left_out


# ---------------------------------------------------------------------------------------------- Cathedral

def profile_auth():
    """The saved ctcli sign-in, found the way ctcli finds it (CTCLI_CONFIG, else the default file)."""
    try:
        return json.load(open(PROFILE)).get("auth") or {}
    except (OSError, ValueError, AttributeError):
        return {}


def signed_in():
    return bool(os.environ.get("CTCLI_API_KEY") or profile_auth().get("api_key"))


class Api:
    def __init__(self):
        auth = profile_auth()
        self.base = (os.environ.get("CTCLI_API_BASE") or auth.get("api_base") or "https://cathedral.computer").rstrip("/")
        self.key = os.environ.get("CTCLI_API_KEY") or auth.get("api_key") or ""
        if not self.key:
            die("ctcli is not signed in. Run: ctcli login")

    def call(self, method, path, body=None):
        req = urllib.request.Request(self.base + path, method=method,
                                     data=json.dumps(body).encode() if body is not None else None)
        hdrs = [("Authorization", "Bearer " + self.key), ("Content-Type", "application/json"), ("User-Agent", UA),
                ("Idempotency-Key", "teleport-" + uuid.uuid4().hex)]
        for k, v in hdrs:
            req.add_header(k, v)
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                raw = r.read()
                return r.status, json.loads(raw) if raw else {}
        except urllib.error.HTTPError as e:
            raw = e.read()
            try:
                return e.code, json.loads(raw)
            except ValueError:
                return e.code, {"raw": raw[:300].decode("utf-8", "replace")}


# What ctcli says when the room can no longer be reached or proven (a hotel restart ends or orphans its rooms).
ROOM_LOST = ("nothing proves the room", "The sandbox changed state", "sandbox_not_found", "pool_room_gone",
             "pool_room_stale")


def sh(sid, script, timeout=45):
    """A short command is sealed to the guest and stops at 45 s. A longer one must be sent unsealed,
    so a long command never carries content, only names of files already in the box."""
    if timeout <= 45:
        rc, out = ctcli("sandbox", "exec", sid, "--", "bash", "-lc", script, timeout=200)
    else:
        rc, out = ctcli("sandbox", "exec", sid, "--unsealed", "--timeout", str(timeout), "--", "bash", "-lc", script,
                        timeout=timeout + 120)
    # Only ctcli's own failure counts: a session on screen may be talking about these very phrases.
    if rc != 0 and any(phrase in out for phrase in ROOM_LOST):
        die("the sandbox stopped answering (its hotel may have restarted): " + out.strip().splitlines()[-1][:240]
            + " | Run again without --sandbox to make a new one on the same workspace.")
    return out


def as_user(sid, script, timeout=45):
    q = shlex.quote(f"bash {HOME}/box-start.sh bash -lc {shlex.quote(script)}")
    return sh(sid, f"su {USER} -c {q} 2>&1 | tail -5", timeout)


class Sender:
    """Every file goes through a sealed upload: encrypted on this machine to the checked guest.
    `upload` reaches /work only, so a file lands there and is moved inside the box."""

    def __init__(self, sid, state, evidence_file, measurement):
        self.sid, self.state = sid, state
        # No --expected-measurement: ctcli then checks the guest against Cathedral's signed list itself,
        # signature included, before every send. Our own check above only stops early.
        self.trust = ["--evidence", evidence_file]

    def upload(self, local, remote_tmp):
        if os.path.getsize(local) > MAX_SEALED_FILE:
            die(f"{os.path.basename(local)} is over the 256 MiB sealed upload limit")
        rc, out = ctcli("sandbox", "upload", self.sid, local, remote_tmp, *self.trust, timeout=3600)
        return rc == 0 and "sealed" in out

    def file(self, local, remote, mode="644"):
        if not self.upload(local, "/work/.put.tmp"):
            return False
        return "moved" in sh(self.sid, f"install -D -m {mode} /work/.put.tmp {remote} && rm -f /work/.put.tmp && echo moved")

    def text(self, text, remote):
        tmp = os.path.join(self.state, ".put.tmp")
        fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(text)
        try:
            return self.file(tmp, remote)
        finally:
            os.remove(tmp)

    def folder(self, local_dir, remote_dir, scrub, private_dirs=()):
        tmp = os.path.join(self.state, ".put.tgz")
        n, left_out = pack_folder(local_dir, tmp, scrub, private_dirs)
        try:
            ok = self.upload(tmp, "/work/.put.tgz")
        finally:
            os.remove(tmp)
        if not ok:
            die(f"{local_dir} did not arrive")
        sh(self.sid, f"mkdir -p {remote_dir} && tar xzf /work/.put.tgz -C {remote_dir} 2>/dev/null; rm -f /work/.put.tgz",
           timeout=300)
        return n, left_out


def trusted_measurement(evidence):
    """An early check: the guest's measurement, only if it is a whole entry on the published list (chip ids must not
    match). This does not verify the list's signature; ctcli does that on every sealed send and secret."""
    signed = json.loads(urllib.request.urlopen(urllib.request.Request(SIGNED_LIST, headers={"User-Agent": UA}),
                                               timeout=20).read())
    listed = set()

    def walk(o):
        if isinstance(o, dict):
            for v in o.values():
                walk(v)
        elif isinstance(o, list):
            for v in o:
                walk(v)
        elif isinstance(o, str) and re.fullmatch(r"[0-9a-f]{96}", o):
            listed.add(o)
    walk(signed)
    m = ((evidence.get("attestation") or {}).get("binding") or {}).get("measurement") or ""
    return (m if m in listed else None), signed.get("release")


def seal(sid, ev, m, name, value_file):
    rc, out = ctcli("sandbox", "secret", "seal", sid, "--evidence", ev, "--name", name, "--value-file", value_file,
                    "--send")
    return rc == 0 and "/run/secrets" in out


def private_tmp(state, text):
    fd, path = tempfile_in(state)
    with os.fdopen(fd, "w") as f:
        f.write(text)
    return path


def tempfile_in(state):
    path = os.path.join(state, f".v-{uuid.uuid4().hex}")
    return os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), path


# ---------------------------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("workspace", nargs="?", help="workspace name (default: claude-<project folder>); files under "
                                                 "/workspace can survive a re-make on the same workspace")
    ap.add_argument("--session-id", help="move this Claude Code session: its log goes to the box and is resumed there")
    ap.add_argument("--keys", action="append", default=[], help="comma list of key files or ~/.ssh names to send, "
                    "each sealed alone and placed at the same path under the box home with mode 600. Default: none")
    ap.add_argument("--sandbox", help="finish the setup on this existing sandbox instead of creating one")
    ap.add_argument("--standby", action="store_true", help="the box copy waits; this session keeps the work")
    ap.add_argument("--repo", action="append", default=[], help="owner/name[@branch] to clone under ~/src (repeatable). "
                    "The current folder's repo is added when its branch is pushed")
    ap.add_argument("--project-dir", default=os.getcwd(), help="the project folder (default: the current folder)")
    ap.add_argument("--claude-token-file", help="a `claude setup-token` token in a file (mode 600). Default: the "
                    "CLAUDE_CODE_OAUTH_TOKEN environment variable; with neither, the box waits for you to sign in")
    ap.add_argument("--secrets-dir", action="append", default=[], help="a folder whose values are stripped from "
                    "every copy (repeatable). Nothing in it is sent")
    ap.add_argument("--no-github", action="store_true", help="do not seal a GitHub token into the box")
    ap.add_argument("--no-skills", action="store_true", help="do not send ~/.claude/skills")
    ap.add_argument("--template", default="sealed-4x8")
    ap.add_argument("--max-spend-usd", type=float, default=5)
    ap.add_argument("--lifetime", type=int, default=MAX_LIFETIME)
    ap.add_argument("--wait", type=int, default=420, help="seconds to wait for the box session's first reply")
    ap.add_argument("--state-dir", default=os.path.expanduser("~/.cathedral/teleport"))
    ap.add_argument("--dry-run", action="store_true", help="list what would travel and stop; nothing is created")
    a = ap.parse_args()

    project = os.path.abspath(a.project_dir)
    if not a.workspace:
        a.workspace = ("claude-" + re.sub(r"[^a-z0-9]+", "-", os.path.basename(project).lower())).strip("-")[:40]
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,40}", a.workspace):
        die("workspace name: lower case letters, digits and dashes only, 2 to 41 characters")
    if a.session_id and not re.fullmatch(UUID, a.session_id):
        die("--session-id must be a session UUID")
    if a.sandbox and not re.fullmatch(UUID, a.sandbox):
        die("--sandbox must be a sandbox UUID")
    mode = "standby" if a.standby else "takeover"

    # 0. Preflight and the list of what travels.
    rc, v = run([CTCLI, "--version"]) if os.path.exists(CTCLI) else (1, "")
    mv = re.search(r"(\d+)\.(\d+)\.(\d+)", v or "")
    if rc != 0 or not mv:
        die("ctcli is not installed. Install it: curl -fsSL https://cathedral.computer/install.sh | sh")
    if tuple(map(int, mv.groups())) < MIN_CTCLI:
        die(f"ctcli {mv.group(0)} is too old. Install the current one: curl -fsSL https://cathedral.computer/install.sh | sh")
    if not signed_in() and not a.dry_run:
        die("ctcli is not signed in. Run: ctcli login")
    token_text = ""
    if a.claude_token_file:
        if not os.path.isfile(a.claude_token_file):
            die(f"--claude-token-file {a.claude_token_file}: no such file")
        token_text = open(a.claude_token_file).read().strip()
    elif os.environ.get("CLAUDE_CODE_OAUTH_TOKEN", "").strip():
        token_text = os.environ["CLAUDE_CODE_OAUTH_TOKEN"].strip()
    gh_ok = bool(shutil.which("gh")) and run(["gh", "auth", "status"])[0] == 0
    log_path = find_session(a.session_id) if a.session_id else None
    keys = resolve_keys(a.keys)

    repos = list(a.repo)
    top, spec, problems = repo_status(project)
    dirty = []
    if top:
        if problems:
            dirty.append(f"{top}: " + ", ".join(problems))
        if spec and not any(r.split("@")[0] == spec.split("@")[0] for r in repos):
            repos.append(spec)
    for d in sorted(glob.glob(os.path.join(project, "*", ".git"))):
        t, _, p = repo_status(os.path.dirname(d))
        if t and p:
            dirty.append(f"{t}: " + ", ".join(p))
    for r in repos:
        if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(@[A-Za-z0-9_./-]+)?", r):
            die(f"--repo {r}: expected owner/name or owner/name@branch")
    if repos and not gh_ok:
        die("gh is not signed in, so repos cannot be cloned in the box. Run: gh auth login (or leave out --repo)")

    memory = os.path.join(os.path.dirname(log_path), "memory") if log_path else ""
    rules = []  # (local file, box path)
    for local, box in ((os.path.expanduser("~/.claude/CLAUDE.md"), f"{HOME}/.claude/CLAUDE.md"),
                       (os.path.expanduser("~/CLAUDE.md"), f"{HOME}/CLAUDE.md")):
        if os.path.isfile(local):
            rules.append((local, box))
    for cand in (os.path.join(project, "CLAUDE.md"), os.path.join(project, ".claude", "CLAUDE.md")):
        if os.path.isfile(cand) and not any(os.path.samefile(cand, r[0]) for r in rules):
            in_repo = top and os.path.abspath(cand).startswith(top + os.sep) and spec
            if not in_repo:  # a pushed repo brings its own CLAUDE.md
                rules.append((cand, f"{HOME}/PROJECT-CLAUDE.md"))
            break
    skills = os.path.expanduser("~/.claude/skills")

    say(f"teleport: workspace {a.workspace} | {mode} | ctcli {mv.group(0)}")
    say("travels:")
    say("  session log:", f"{log_path} ({os.path.getsize(log_path) / 1048576:.0f} MiB, secrets stripped)" if log_path else "none")
    say("  memory:", memory if memory and os.path.isdir(memory) else "none")
    say("  skills:", skills if os.path.isdir(skills) and not a.no_skills else "none")
    say("  rules:", ", ".join(l for l, _ in rules) or "none")
    say("  repos (cloned from GitHub):", ", ".join(repos) or "none")
    say("  Claude token:", "yes, sealed" if token_text else "no: the box waits until you sign in (see the end)")
    say("  GitHub token:", "yes, sealed" if gh_ok and not a.no_github else "no")
    say("  keys:", ", ".join(k["label"] for k in keys) or "none (only keys named with --keys travel)")
    say("does not travel: uncommitted files, local clones, any key or credential not named above, "
        "scheduled loops, background agents and watchers")
    if dirty:
        say("NOT PUSHED, will not travel:")
        for d in dirty:
            say("  " + d)
    if a.dry_run:
        say("dry run: nothing was created or sent")
        return 0

    state = os.path.join(a.state_dir, a.workspace)
    os.makedirs(state, mode=0o700, exist_ok=True)
    os.chmod(state, 0o700)
    api = Api()

    # 1. The sandbox, on the workspace.
    if a.sandbox:
        sid = a.sandbox
        st, d = api.call("GET", f"/v1/sandboxes/{sid}")
    else:
        body = {"template": a.template, "required_hardware": "amd_sev_snp", "network": "internet",
                "lifetime_seconds": min(a.lifetime, MAX_LIFETIME), "max_spend_usd": a.max_spend_usd,
                "workspace": a.workspace, "labels": {"purpose": "teleport", "workspace": a.workspace}}
        for _ in range(8):
            st, d = api.call("POST", "/v1/sandboxes", body)
            if st != 409:
                break
            say("the workspace is still held by a sandbox that is being deleted; waiting 15 s")
            time.sleep(15)
        sid = d.get("id")
        if not sid:
            die(f"create answered HTTP {st}: {json.dumps(d)[:300]}")
        for _ in range(80):
            st, d = api.call("GET", f"/v1/sandboxes/{sid}")
            if d.get("state") in ("running", "failed", "stopped", "deleted"):
                break
            time.sleep(3)
    say("sandbox:", sid, "| state:", d.get("state"), "| expires:", d.get("lifetime_deadline_at"))
    if d.get("state") != "running":
        die("the sandbox is not running")
    open(os.path.join(state, "box-id.txt"), "w").write(sid + "\n")

    # 2. Tools: longer than 45 s, so unsealed, detached, and polled through a log file. No content in it.
    if "SETUP_OK" not in sh(sid, "tail -3 /work/setup.log 2>/dev/null"):
        setup = ("export DEBIAN_FRONTEND=noninteractive; { apt-get update -qq && apt-get install -y -qq "
                 "--no-install-recommends ca-certificates curl git tmux nodejs npm gh procps less openssh-client && "
                 "npm install -g @anthropic-ai/claude-code && claude --version && echo SETUP_OK; } > /work/setup.log 2>&1; "
                 "echo SETUP_END >> /work/setup.log")
        ctcli("sandbox", "exec", sid, "--unsealed", "--timeout", "1800", "--detach", "--", "bash", "-lc", setup)
        for _ in range(60):
            if "SETUP_END" in sh(sid, "tail -2 /work/setup.log 2>/dev/null"):
                break
            time.sleep(15)
    if "SETUP_OK" not in sh(sid, "tail -4 /work/setup.log"):
        die("tool install failed; read /work/setup.log in the sandbox")
    say("tools: ok")

    # 3. A user whose home is in the workspace. Paths from the old machine that point into ~/.claude keep working.
    old_home = os.path.expanduser("~")
    old_slug = os.path.basename(os.path.dirname(log_path)) if log_path else ""
    links = f"mkdir -p {shlex.quote(old_home)} && ln -sfn {HOME}/.claude {shlex.quote(old_home)}/.claude; " \
        if old_home != HOME else ""
    if old_slug and old_slug != SLUG:
        links += f"ln -sfn {SLUG} {HOME}/.claude/projects/{shlex.quote(old_slug)}; "
    sh(sid, f"id {USER} >/dev/null 2>&1 || {{ getent passwd 1000 >/dev/null && useradd -d {HOME} -s /bin/bash {USER} "
            f"|| useradd -u 1000 -d {HOME} -s /bin/bash {USER}; }}; "
            f"mkdir -p {HOME}/src {HOME}/.claude/projects/{SLUG}; {links}"
            f"chown -R {USER}: {HOME}/src {HOME}/.claude; chown {USER}: {HOME}")

    # 4. Trust check. Nothing of the user's is sent before the guest's measurement is on the signed list.
    ev = os.path.join(state, f"evidence-{sid[:8]}.json")
    ctcli("sandbox", "evidence", sid, "-o", ev, "--force")
    evidence = json.load(open(ev))
    m, release = trusted_measurement(evidence)
    say("hotel:", evidence.get("hotel"), "| signed list release:", release, "| measurement on the list:", bool(m))
    if not m:
        die("the guest's measurement is not on the signed list; nothing was sent")
    send = Sender(sid, state, ev, m)
    values = secret_values(DEFAULT_SECRET_FILES + [k["local"] for k in keys], a.secrets_dir, token_text)
    scrub = Scrubber(values)

    # 5. Scripts, first message, rules, memory, skills. All sealed, all scrubbed.
    has_session = "yes" in sh(sid, f"ls {HOME}/.claude/projects/{SLUG}/*.jsonl >/dev/null 2>&1 && echo yes || echo no")
    key_note = ("The owner sent these keys, at these paths, readable only by you, gone when this sandbox ends: "
                + ", ".join(k["box"] for k in keys) + ". ") if keys else ""
    rules_note = "Read ~/PROJECT-CLAUDE.md: it is the project's CLAUDE.md. " \
        if any(b.endswith("PROJECT-CLAUDE.md") for _, b in rules) else ""
    text = RESUMED if log_path else (REMADE if has_session else FRESH)
    prompt = text.format(host=socket.gethostname(), home=HOME, user=USER, old_home=old_home, rules=rules_note,
                         keys=key_note, writer=WRITER[mode], then=THEN[mode])
    ok = [send.file(os.path.join(HERE, "box-start.sh"), f"{HOME}/box-start.sh", "755"),
          send.file(os.path.join(HERE, "start-tmux.sh"), f"{HOME}/start-tmux.sh", "755"),
          send.text(prompt, f"{HOME}/first-prompt.txt"),
          send.text(f"{a.workspace} on Cathedral\n", f"{HOME}/app-name.txt"),
          send.text((a.session_id or "") + "\n", f"{HOME}/resume-id.txt")]
    if "new" in sh(sid, f"test -f {HOME}/.claude.json && echo kept || echo new"):
        conf = open(os.path.join(HERE, "claude.json.tmpl")).read().replace("/work/home", HOME)
        ok.append(send.text(conf, f"{HOME}/.claude.json"))
    for local, box in rules:
        ok.append(send.text(scrub.blob(open(local, "rb").read()).decode("utf-8", "replace"), box))
    say("scripts, first message and rules sent:", all(ok))
    if not all(ok):
        die("a file did not arrive")
    left_out_all = []
    if memory and os.path.isdir(memory):
        n, lo = send.folder(memory, f"{HOME}/.claude/projects/{SLUG}/memory", scrub, a.secrets_dir)
        left_out_all += ["memory/" + x for x in lo]
        say(f"memory: {n} files")
    if os.path.isdir(skills) and not a.no_skills:
        n, lo = send.folder(skills, f"{HOME}/.claude/skills", scrub, a.secrets_dir)
        left_out_all += ["skills/" + x for x in lo]
        say(f"skills: {n} files")
    if left_out_all:
        say("left out because they look like keys or credentials:", ", ".join(left_out_all[:20])
            + (f" and {len(left_out_all) - 20} more" if len(left_out_all) > 20 else ""))

    # 6. The session's log: stripped of secrets here, sealed to the guest, unpacked and checked there.
    if log_path:
        gz = os.path.join(state, f"session-{a.session_id[:8]}.jsonl.gz")
        t0 = time.time()
        sha = scrub.log(log_path, gz)
        say(f"log: {os.path.getsize(log_path) / 1048576:.0f} MiB, {os.path.getsize(gz) / 1048576:.0f} MiB packed | "
            f"{time.time() - t0:.0f} s")
        t0 = time.time()
        try:
            sent = send.upload(gz, "/work/.session.gz")
        finally:
            os.remove(gz)
        if not sent:
            die("the session log did not arrive")
        dest = f"{HOME}/.claude/projects/{SLUG}/{a.session_id}.jsonl"
        got = sh(sid, f"gunzip -c /work/.session.gz > {dest} && rm -f /work/.session.gz && chown {USER}: {dest} && "
                      f"sha256sum {dest} | cut -d' ' -f1", timeout=600)
        same = sha in got
        say(f"log in the box, sealed transfer {time.time() - t0:.0f} s | checksum matches: {same}")
        if not same:
            die("the log in the box differs from the copy that was sent")
    say("stripped from the copies:", scrub.counts or "nothing", f"| checked against {len(values)} stored values")
    if scrub.sources:
        say("note: your files on this machine hold values from these places (the copies do not): "
            + ", ".join(sorted(scrub.sources)))
    del values
    sh(sid, f"chown -R {USER}: {HOME}/.claude 2>/dev/null; chown {USER}: {HOME}/* {HOME}/.claude.json 2>/dev/null; true",
       timeout=300)

    # 7. Tokens and named keys, each sealed to this guest. A new sandbox is a new boot, so this is redone every time.
    if token_text:
        tmp = private_tmp(state, token_text)
        try:
            okc = seal(sid, ev, m, "claude_oauth_token", tmp)
        finally:
            os.remove(tmp)
        say("Claude token sealed:", okc)
        if not okc:
            die("sealing the Claude token failed")
    if gh_ok and not a.no_github:
        tok = subprocess.run(["gh", "auth", "token"], capture_output=True, text=True).stdout.strip()
        if tok:
            tmp = private_tmp(state, tok)
            try:
                okg = seal(sid, ev, m, "github_token", tmp)
            finally:
                os.remove(tmp)
            say("GitHub token sealed:", okg)
            if not okg:
                die("sealing the GitHub token failed (run again with --no-github to go without it)")
        del tok
    placed = []
    for k in keys:
        if not seal(sid, ev, m, k["name"], k["local"]):
            die(f"sealing the key {k['label']} failed; nothing else was placed")
        box, parent = shlex.quote(k["box"]), shlex.quote(os.path.dirname(k["box"]))
        out = sh(sid, f"set -e; mkdir -p {KEYS_DIR}; chmod 700 {KEYS_DIR}; chown {USER}: {KEYS_DIR}; "
                      f"install -m 600 -o {USER} -g {USER} /run/secrets/{k['name']} {KEYS_DIR}/{k['name']}; "
                      f"install -d -m 700 -o {USER} -g {USER} {parent}; ln -sfn {KEYS_DIR}/{k['name']} {box}; "
                      f"chown -h {USER}: {box}; echo MODE $(stat -L -c %a {box})")
        mode_ok = "MODE 600" in out
        say(f"key {k['label']}: sealed, placed at {k['box']}, mode 600: {mode_ok}")
        if not mode_ok:
            die(f"the key {k['label']} was sealed but not placed")
        placed.append(k["box"])

    # 8. Repos under ~/src (a clone can take longer than 45 s).
    for r in repos:
        name, _, branch = r.partition("@")
        short = shlex.quote("src/" + name.split("/")[-1])
        flag = f"-- --branch {shlex.quote(branch)}" if branch else ""
        got = as_user(sid, f"if test -d {short}/.git; then cd {short} && git fetch -q origin && echo fetched; "
                           f"else gh repo clone {shlex.quote(name)} {short} {flag} && echo cloned; fi", timeout=600)
        say(f"repo {r}:", (got.splitlines() or ["?"])[-1][:80])

    # 9. Claude Code in tmux, as the user. With a log it resumes the same session.
    console = f"{api.base}/console/?sandbox={sid}&tab=shell"
    box_signed_in = "yes" in sh(sid, f"test -s {HOME}/.claude/.credentials.json && echo yes || echo no")
    answered, app_link = False, ""
    if token_text or box_signed_in:
        sh(sid, f"su {USER} -c 'tmux kill-session -t claude' 2>/dev/null; su {USER} -c 'bash {HOME}/start-tmux.sh' | tail -1")
        pane, deadline = "", time.time() + a.wait
        while time.time() < deadline:
            time.sleep(15)
            pane = sh(sid, f"su {USER} -c 'tmux capture-pane -p -J -S -300 -t claude' | sed 's/[[:space:]]*$//' | "
                           f"grep -v '^$' | tail -60")
            if MARKER in pane or "CLAUDE_EXITED" in pane:
                break
        answered = MARKER in pane
        links = re.findall(r"https://claude\.ai/code/\S+", pane)
        app_link = links[-1] if links else ""
        say("box session answered:", answered)
        say("\n".join("   " + l[:170] for l in pane.splitlines()[-10:]))
    else:
        say("box session: not started, because no Claude token was given and the box is not signed in.")

    exp = api.call("GET", f"/v1/sandboxes/{sid}")[1].get("lifetime_deadline_at")
    say("")
    say(f"BOX {sid} | workspace {a.workspace} | ends {exp} (24 hours after creation at most) | "
        f"spend cap ${a.max_spend_usd:g}")
    say("keys placed:", ", ".join(placed) or "none")
    say(f"talk to it:  ctcli sandbox exec {sid} -- su {USER} -c \"tmux send-keys -t claude 'your message' Enter\"")
    say(f"read it:     ctcli sandbox exec {sid} -- su {USER} -c 'tmux capture-pane -p -t claude'")
    say(f"in the Shell tab:  su {USER} -c 'tmux attach -t claude'   (detach: Ctrl-b then d)")
    if app_link:
        say("Claude app:", app_link)
    elif token_text or box_signed_in:
        say(f"Claude app: sign in once for this workspace: bash {HERE}/sign-in.sh {sid}")
    else:
        say(f"start it:    bash {HERE}/sign-in.sh {sid}   (signs the box in to Claude, then starts the session)")
    say("The Shell tab is a real terminal but it is not sealed: what you type there passes Cathedral's API as plain text.")
    say(f"LINK {console}")
    return 0 if (answered or not (token_text or box_signed_in)) else 2


if __name__ == "__main__":
    sys.exit(main())
