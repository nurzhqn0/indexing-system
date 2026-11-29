"""scripts/check_paths.sh: the paper/secret path guard that scripts/check.sh runs."""
import shutil
import subprocess
from pathlib import Path

import pytest

if shutil.which("git") is None:
    pytest.skip("git not installed", allow_module_level=True)

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "check_paths.sh"
XLSX = "supplementary/KOKSNVO_list_2026-09-15.xlsx"


def git(repo, *args):
    subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=repo, check=True, capture_output=True,
    )


def write(repo, rel, text="x\n"):
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def run_guard(repo):
    return subprocess.run(
        ["bash", "scripts/check_paths.sh"], cwd=repo, capture_output=True, text=True
    )


@pytest.fixture
def repo(tmp_path):
    git(tmp_path, "init", "-q", "-b", "main")
    (tmp_path / "scripts").mkdir()
    shutil.copy(SCRIPT, tmp_path / "scripts" / "check_paths.sh")
    write(tmp_path, "README.md")
    write(tmp_path, "docs/lit/references.bib", "@a{}\n")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-q", "-m", "init")
    return tmp_path


def test_clean_repo_passes(repo):
    assert run_guard(repo).returncode == 0


def test_staged_paper_path_fails_and_is_named(repo):
    write(repo, "docs/paper/x.md")
    git(repo, "add", "docs/paper/x.md")
    r = run_guard(repo)
    assert r.returncode == 1
    assert "docs/paper/x.md" in r.stdout + r.stderr


def test_supplementary_importer_input_is_allowed(repo):
    write(repo, XLSX)
    git(repo, "add", XLSX)
    assert run_guard(repo).returncode == 0


def test_other_supplementary_file_fails(repo):
    write(repo, "supplementary/notes.pdf")
    git(repo, "add", "supplementary/notes.pdf")
    assert run_guard(repo).returncode == 1


def test_tracked_env_fails_but_env_example_passes(repo):
    write(repo, "deploy/.env.example")
    git(repo, "add", "deploy/.env.example")
    assert run_guard(repo).returncode == 0
    write(repo, "deploy/.env", "SECRET=1\n")
    git(repo, "add", "-f", "deploy/.env")
    r = run_guard(repo)
    assert r.returncode == 1
    assert "deploy/.env" in r.stdout + r.stderr


def test_references_bib_edit_on_branch_fails(repo):
    git(repo, "checkout", "-q", "-b", "feature")
    write(repo, "docs/lit/references.bib", "@a{}\n@b{}\n")
    r = run_guard(repo)
    assert r.returncode == 1
    assert "docs/lit/references.bib" in r.stdout + r.stderr


def test_non_ascii_and_quoted_names_are_caught(repo):
    names = ["docs/paper/статья.md", 'supplementary/a"b.txt']
    for n in names:
        write(repo, n)
        git(repo, "add", n)
    r = run_guard(repo)
    assert r.returncode == 1
    for n in names:
        assert n in r.stdout


def test_references_bib_rename_on_branch_fails(repo):
    git(repo, "checkout", "-q", "-b", "feature")
    git(repo, "mv", "docs/lit/references.bib", "docs/lit/refs.bib")
    r = run_guard(repo)
    assert r.returncode == 1
    assert "docs/lit/references.bib" in r.stdout


def test_staged_references_bib_edit_fails_even_if_worktree_reverted(repo):
    git(repo, "checkout", "-q", "-b", "feature")
    write(repo, "docs/lit/references.bib", "@a{}\n@b{}\n")
    git(repo, "add", "docs/lit/references.bib")
    write(repo, "docs/lit/references.bib", "@a{}\n")
    assert run_guard(repo).returncode == 1


def test_named_env_variant_fails(repo):
    write(repo, "deploy/prod.env.local", "SECRET=1\n")
    git(repo, "add", "-f", "deploy/prod.env.local")
    r = run_guard(repo)
    assert r.returncode == 1
    assert "deploy/prod.env.local" in r.stdout


def test_branch_without_main_fails_loudly(tmp_path):
    git(tmp_path, "init", "-q", "-b", "feature")
    (tmp_path / "scripts").mkdir()
    shutil.copy(SCRIPT, tmp_path / "scripts" / "check_paths.sh")
    write(tmp_path, "README.md")
    git(tmp_path, "add", ".")
    git(tmp_path, "commit", "-q", "-m", "init")
    r = run_guard(tmp_path)
    assert r.returncode == 1
    assert "main" in r.stdout


def test_staged_removal_of_leaked_file_passes(repo):
    write(repo, "docs/paper/leak.md")
    git(repo, "add", "-f", "docs/paper/leak.md")
    git(repo, "commit", "-q", "-m", "leak")
    git(repo, "rm", "-q", "--cached", "docs/paper/leak.md")
    assert run_guard(repo).returncode == 0


def test_references_bib_edit_on_main_is_not_checked(repo):
    write(repo, "docs/lit/references.bib", "@a{}\n@b{}\n")
    assert run_guard(repo).returncode == 0
