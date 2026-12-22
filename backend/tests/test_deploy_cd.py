"""deploy/cd.sh and deploy/backend_changed.sh, run in a throwaway checkout with stub docker and curl."""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

if shutil.which("git") is None:
    pytest.skip("git not installed", allow_module_level=True)

DEPLOY = Path(__file__).resolve().parents[2] / "deploy"

STUBS = {
    "docker": r"""
case "$*" in
  *" ps -aq "*) echo cid ;;
  inspect*) echo "indexing-api:$(cat "$STATE/live")" ;;
  info*) echo / ;;
  *" up "*)
    case "$*" in *" -f - "*) cat ;; *) cat deploy/docker-compose.prod.yml ;; esac > "$STATE/compose"
    echo "$GIT_SHA" > "$STATE/live" ;;
  *pg_dump*) [ ! -e "$STATE/dump_fails" ] || exit 1; echo dump ;;
esac""",
    "curl": r"""
app=$(git show "$(cat "$STATE/live"):backend/app/main.py")
code=200
[[ "$app" == *ok* ]] && ! grep -q BROKEN "$STATE/compose" || code=500
[[ "${!#}" != */api/new || "$app" == *new* ]] || code=404
printf '{"articles":1,"results":[{}]}\n%s' "$code" """,
    "df": 'echo header; echo "disk 1 1 99999999 1 /"',
    "sleep": "exit 0",
}
MAC_STUBS = {
    "flock": "exit 0",
    "tail": r"""
[[ "$*" == *--pid=* ]] || exec /usr/bin/tail "$@"
while kill -0 "${4#--pid=}" 2>/dev/null; do /bin/sleep 0.05; done
cat "$5" """,
}


class Server:
    def __init__(self, tmp):
        self.dev, self.vps, self.state = tmp / "dev", tmp / "vps", tmp / "state"
        self.backups = tmp / "home" / "backups"
        self.env = {
            "PATH": f"{tmp / 'bin'}:{os.environ['PATH']}", "HOME": str(tmp / "home"), "STATE": str(self.state),
            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid",
        }
        for d in (self.dev, self.state, self.backups, tmp / "bin"):
            d.mkdir(parents=True)
        for name, body in {**STUBS, **(MAC_STUBS if sys.platform == "darwin" else {})}.items():
            (tmp / "bin" / name).write_text(f"#!/usr/bin/env bash\n{body}\n")
            (tmp / "bin" / name).chmod(0o755)
        self.git("init", "-q", "-b", "main")
        (self.dev / "deploy").mkdir()
        for f in DEPLOY.glob("*.sh"):
            shutil.copy(f, self.dev / "deploy")
        self.first = self.commit({"backend/app/main.py": "ok\n", "deploy/docker-compose.prod.yml": "good\n",
                                  ".gitignore": ".prev_sha\n"}, push=False)
        self.git("clone", "-q", "--bare", ".", str(tmp / "origin.git"))
        self.git("remote", "add", "origin", str(tmp / "origin.git"))
        self.git("clone", "-q", str(tmp / "origin.git"), str(self.vps))
        (self.state / "live").write_text(self.first[:7])
        (self.state / "compose").write_text("good\n")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.dev, env=self.env, check=True,
                              capture_output=True, text=True).stdout.strip()

    def commit(self, files, push=True):
        for rel, text in files.items():
            (self.dev / rel).parent.mkdir(parents=True, exist_ok=True)
            (self.dev / rel).write_text(text)
        self.git("add", ".")
        self.git("commit", "-q", "-m", "c")
        if push:
            self.git("push", "-q", "origin", "main")
        return self.git("rev-parse", "HEAD")

    def deploy(self, sha):
        return subprocess.run(["bash", str(self.vps / "deploy" / "cd.sh")], cwd="/", timeout=60,
                              env={**self.env, "SSH_ORIGINAL_COMMAND": sha}, capture_output=True, text=True)

    def live(self):
        return (self.state / "live").read_text().strip(), (self.state / "compose").read_text()

    def backend_changed(self, base, head):
        return subprocess.run(["bash", "deploy/backend_changed.sh", base, head], cwd=self.dev, env=self.env,
                              capture_output=True).returncode == 0


@pytest.fixture
def server(tmp_path):
    return Server(tmp_path)


def test_good_commit_goes_live(server):
    sha = server.commit({"backend/app/main.py": "ok v2\n"})
    r = server.deploy(sha)
    assert r.returncode == 0, r.stdout + r.stderr
    assert sha.startswith(server.live()[0])


def test_failed_commit_rolls_back_image_and_compose_file(server):
    sha = server.commit({"backend/app/main.py": "crash\n", "deploy/docker-compose.prod.yml": "BROKEN\n"})
    r = server.deploy(sha)
    assert r.returncode == 1
    assert server.live() == (server.first[:7], "good\n")


def test_rollback_is_checked_with_the_old_smoke_test(server):
    smoke = (DEPLOY / "smoke.sh").read_text()
    new = smoke.replace("exit $fail", "check new /api/new articles\nexit $fail")
    assert new != smoke
    r = server.deploy(server.commit({"backend/app/main.py": "crash\n", "deploy/smoke.sh": new}))
    assert r.returncode == 1
    assert "was rolled back" in r.stdout
    assert "also fails" not in r.stdout


def test_failed_dump_stops_the_deploy_and_keeps_old_dumps(server):
    for i in range(5):
        (server.backups / f"pre-deploy-2026010{i}-000000-old.dump").write_text("dump\n")
    (server.state / "dump_fails").touch()
    r = server.deploy(server.commit({"backend/app/main.py": "ok v2\n"}))
    assert r.returncode != 0
    assert server.live()[0] == server.first[:7]
    dumps = list(server.backups.glob("*.dump"))
    assert len(dumps) == 5 and all(d.stat().st_size for d in dumps)


@pytest.mark.parametrize("path, changed", [
    ("backend/app/main.py", True),
    ("backend/sql/005_x.sql", True),
    ("deploy/docker-compose.prod.yml", True),
    ("backend/tests/test_x.py", False),
    ("frontend/src/App.vue", False),
    ("deploy/README.md", False),
])
def test_backend_changed(server, path, changed):
    head = server.commit({path: "changed\n"}, push=False)
    assert server.backend_changed(server.first, head) is changed


def test_reverted_backend_change_still_counts(server):
    """The reverted commit may be live, so the revert has to be offered for deploy."""
    server.commit({"backend/app/main.py": "ok v2\n"}, push=False)
    revert = server.commit({"backend/app/main.py": "ok\n"}, push=False)
    assert server.backend_changed(server.first, revert)


@pytest.mark.parametrize("base", ["", "deploy", "0" * 40])
def test_unknown_base_counts_as_changed(server, base):
    assert server.backend_changed(base, server.first)
