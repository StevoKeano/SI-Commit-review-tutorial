import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("build_pr_tutorial", ROOT / "build_pr_tutorial.py")
bpt = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = bpt
SPEC.loader.exec_module(bpt)


SAMPLE_DIFF = """diff --git a/foo.py b/foo.py
index 1111111..2222222 100644
--- a/foo.py
+++ b/foo.py
@@ -1,3 +1,4 @@
-import os
+import os
+import sys
 
 def main():
-    return 1
+    return 2
diff --git a/bar.txt b/bar.txt
new file mode 100644
index 0000000..3333333
--- /dev/null
+++ b/bar.txt
@@ -0,0 +1,2 @@
+hello
+world
"""


def test_compact_diff_keeps_changes_and_drops_context():
    compact = bpt.compact_diff_for_digest(SAMPLE_DIFF)
    assert "=== FILE: foo.py ===" in compact
    assert "=== FILE: bar.txt ===" in compact
    assert "@@ -1,3 +1,4 @@" in compact
    assert "+import sys" in compact
    assert "-    return 1" in compact
    assert "+    return 2" in compact
    assert "+hello" in compact
    # context/noise removed
    assert " def main():" not in compact
    assert "index 1111111..2222222 100644" not in compact
    assert "--- a/foo.py" not in compact
    assert "+++ b/foo.py" not in compact


def test_filter_files_for_scope_include_exclude():
    files = [{"file": "src/app.js"}, {"file": "src/util.js"}, {"file": "tests/test_app.py"}]
    assert [f["file"] for f in bpt.filter_files_for_scope(files, include=["src/*"])] == ["src/app.js", "src/util.js"]
    assert [f["file"] for f in bpt.filter_files_for_scope(files, include=["src/*"], exclude=["*util*"])] == ["src/app.js"]
    assert bpt.filter_files_for_scope(files) == files


def test_parse_numstat_text_counts_added_removed():
    rows = bpt.parse_numstat_text(SAMPLE_DIFF)
    by = {r["file"]: r for r in rows}
    assert by["foo.py"]["ins"] == 3
    assert by["foo.py"]["del"] == 2
    assert by["bar.txt"]["ins"] == 2
    assert by["bar.txt"]["del"] == 0


def test_extract_files_and_hunks_parses_and_splits_metadata():
    files = bpt.extract_files_and_hunks(SAMPLE_DIFF)
    assert [f["file"] for f in files] == ["foo.py", "bar.txt"]
    assert files[0]["hunks"][0]["hunkHeader"].startswith("@@")
    assert "import sys" in files[0]["hunks"][0]["clean"]
    assert "diff --git" not in files[0]["hunks"][0]["diff"]


def test_estimate_and_budget_math():
    est = bpt.estimate_digest_chars(100, 20, 2, compact=True)
    assert est == (120 * 45 + 120 * 2)
    overhead = bpt.estimate_prompt_overhead_chars("log", "stat", 3)
    assert overhead == len("log") + len("stat") + 1800 + 60 * 3
    budget = bpt.chars_budget_for_num_ctx(65536, 8192, overhead)
    expected = int((65536 - 8192 - 1500) * 3.0 * 0.80) - overhead
    assert budget == max(expected, 1000)


def test_suggest_file_splits_respects_budget():
    rows = [
        {"file": "a.py", "ins": 200, "del": 0},  # compact est 9120
        {"file": "b.py", "ins": 200, "del": 0},  # 9120
        {"file": "c.py", "ins": 10, "del": 0},   # 570
    ]
    # a alone fills budget (9120+200 overhead check for next item); b+c fits (9120+570+200 <= 10000)
    groups = bpt.suggest_file_splits(rows, budget_chars=10000, compact=True, overhead_chars=200)
    assert [[r["file"] for r in g] for g in groups] == [["a.py"], ["b.py", "c.py"]]

    # tighter budget forces each file into its own group
    groups2 = bpt.suggest_file_splits(rows, budget_chars=9500, compact=True, overhead_chars=200)
    assert [[r["file"] for r in g] for g in groups2] == [["a.py"], ["b.py"], ["c.py"]]


def test_detect_num_ctx_env_override(monkeypatch):
    monkeypatch.setenv("TUTORIAL_NUM_CTX", "65536")
    n, src = bpt.detect_num_ctx()
    assert n == 65536
    assert src == "env:TUTORIAL_NUM_CTX"


def test_detect_num_ctx_from_ollama_show(monkeypatch):
    monkeypatch.delenv("TUTORIAL_NUM_CTX", raising=False)

    def fake_http_json(url, payload=None, timeout=5):
        assert url.endswith("/api/show")
        return {"model_info": {"qwen3.context_length": 131072}}

    monkeypatch.setattr(bpt, "_http_json", fake_http_json)
    n, src = bpt.detect_num_ctx("qwen3:latest")
    assert n == 131072
    assert "context_length" in src


def test_detect_num_ctx_from_ollama_ps(monkeypatch):
    monkeypatch.delenv("TUTORIAL_NUM_CTX", raising=False)

    def fake_http_json(url, payload=None, timeout=5):
        if url.endswith("/api/show"):
            return {"model_info": {}}
        if url.endswith("/api/ps"):
            return {"models": [{"name": "qwen4-cc:latest", "context_length": 32768}]}
        raise AssertionError(url)

    monkeypatch.setattr(bpt, "_http_json", fake_http_json)
    n, src = bpt.detect_num_ctx("qwen4-cc:latest")
    assert n == 32768
    assert src == "ollama:/api/ps:context_length"


def test_extract_json_obj_fenced():
    obj = bpt.extract_json_obj("```json\n{\"a\": 1, \"b\": [2]}\n```")
    assert obj == {"a": 1, "b": [2]}


def test_extract_json_obj_with_wrapped_text():
    obj = bpt.extract_json_obj("here you go\n{\"ok\": true, \"n\": 3}\nthanks")
    assert obj == {"ok": True, "n": 3}


def test_detect_num_ctx_unknown(monkeypatch):
    monkeypatch.delenv("TUTORIAL_NUM_CTX", raising=False)
    monkeypatch.setattr(bpt, "_http_json", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("nope")))
    n, src = bpt.detect_num_ctx("no-model")
    assert n is None
    assert src == "unknown"


def test_chars_budget_floor():
    assert bpt.chars_budget_for_num_ctx(num_ctx=1024, max_tokens=8192, overhead_chars=999999) == 1000


def _git(repo, *args):
    subprocess.check_call(["git", *args], cwd=repo, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _make_tiny_repo(tmp_path: Path) -> Path:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.email", "t@example.com")
    _git(repo, "config", "user.name", "Test")
    (repo / "a.py").write_text("def a():\n    return 1\n", encoding="utf-8")
    (repo / "b.py").write_text("def b():\n    return 1\n", encoding="utf-8")
    _git(repo, "add", "a.py", "b.py")
    _git(repo, "commit", "-m", "init")
    (repo / "a.py").write_text("def a():\n    return 2\n\n# extra\n", encoding="utf-8")
    (repo / "b.py").write_text("def b():\n    return 3\n", encoding="utf-8")
    _git(repo, "add", "a.py", "b.py")
    _git(repo, "commit", "-m", "update")
    return repo


def _run_cli(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(ROOT / "build_pr_tutorial.py"), "--repo", str(repo), "--ref", "HEAD", *args],
        cwd=ROOT,
        text=True,
        capture_output=True,
        check=False,
    )


def test_cli_digest_scan_auto_budget_default_picks_zero_when_fits(tmp_path):
    repo = _make_tiny_repo(tmp_path)
    r = _run_cli(repo, "--compact-digest", "--num-ctx", "65536", "--auto-budget", "--digest-scan")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "using firstKchars=0" in r.stdout
    assert "truncated=no" in r.stdout
    assert "cap=unlimited" in r.stdout


def test_cli_digest_scan_explicit_firstkchars_wins(tmp_path):
    repo = _make_tiny_repo(tmp_path)
    r = _run_cli(repo, "--compact-digest", "--num-ctx", "65536", "--auto-budget", "--firstKchars", "20", "--digest-scan")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "explicitly set to 20" in r.stdout
    assert "truncated=yes" in r.stdout
    assert "cap=20" in r.stdout


def test_cli_list_files_and_suggest_splits(tmp_path):
    repo = _make_tiny_repo(tmp_path)
    r = _run_cli(repo, "--compact-digest", "--num-ctx", "32768", "--auto-budget", "--suggest-splits")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "[files] 2 changed files" in r.stdout
    assert "a.py" in r.stdout and "b.py" in r.stdout
    assert "[split] budget=" in r.stdout
    assert "groups=" in r.stdout
    assert "measured_compact=" in r.stdout


def test_cli_include_filters_scope(tmp_path):
    repo = _make_tiny_repo(tmp_path)
    r = _run_cli(repo, "--compact-digest", "--num-ctx", "65536", "--auto-budget", "--include", "a.py", "--digest-scan")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "[scope] selected 1/2 files via include/exclude" in r.stdout
    assert "Files: 1," in r.stdout


def test_check_quiz_list_accepts_valid_and_normalizes_aliases():
    items = [{
        "question": "Q?",
        "choices": ["a", "b", "c", "d"],
        "correctIndex": "2",
        "rationale": "because",
        "reference": "foo.py:1",
    }]
    bpt._check_quiz_list(items, exact=1)
    assert items[0]["q"] == "Q?"
    assert items[0]["options"] == ["a", "b", "c", "d"]
    assert items[0]["answer"] == 2
    assert items[0]["explain"] == "because"
    assert items[0]["ref"] == "foo.py:1"


def test_check_quiz_list_rejects_bad_shape():
    with pytest.raises(ValueError):
        bpt._check_quiz_list([{"q": "x"}], exact=1)


def test_cli_auto_budget_caps_when_too_small(tmp_path):
    repo = _make_tiny_repo(tmp_path)
    # Very small ctx forces a computed cap (auto-budget path) instead of firstKchars=0.
    r = _run_cli(repo, "--compact-digest", "--num-ctx", "2048", "--auto-budget", "--digest-scan")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "exceeds budget" in r.stdout
    assert "setting firstKchars=" in r.stdout
    assert "Use --suggest-splits" in r.stdout
    # cap should be the computed budget floor/limit, not default 7500/unlimited
    assert "cap=1000 " in r.stdout


def test_resolve_ref_and_numstat_on_real_repo(tmp_path):
    repo = _make_tiny_repo(tmp_path)
    sha, rng = bpt.resolve_ref(repo, "HEAD")
    assert len(sha) >= 7
    assert rng.endswith("..HEAD") or ".." in rng
    rows = bpt.parse_numstat(repo, "HEAD~1..HEAD")
    files = {r["file"] for r in rows}
    assert files == {"a.py", "b.py"}
    measured_compact, measured_raw = bpt.measured_compact_chars_for_files(repo, "HEAD~1..HEAD", ["a.py"])
    assert measured_raw > 0
    assert measured_compact > 0
    assert measured_compact <= measured_raw


def test_baseline_html_defaults_three_view_to_hidden():
    assert 'id="threeToggleBtn" type="button" class="pill-btn" title="Toggle 3D view" aria-pressed="false">Show 3D</button>' in bpt.BASELINE_HTML
    assert "let threeHidden = true;" in bpt.BASELINE_HTML
    assert "loadModule(modules[0]);\nsetThreeHidden(true);" in bpt.BASELINE_HTML
    assert "let threeHidden = false;" not in bpt.BASELINE_HTML
    assert ">Hide 3D</button>" not in bpt.BASELINE_HTML


def test_baseline_html_uses_full_width_content_and_scrolling_code():
    assert ".prose { width:100%; max-width:none;" in bpt.BASELINE_HTML
    assert ".tradeoff-grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(220px,1fr)); gap:10px; margin:12px 0; width:100%; max-width:none; }" in bpt.BASELINE_HTML
    assert ".lit-inner { width:100%; max-width:none; margin:0; }" in bpt.BASELINE_HTML
    assert ".sr-card { background:#101b2e; border:1px solid var(--border2); border-radius:9px; padding:13px 15px; margin:14px 0; width:100%; max-width:none; }" in bpt.BASELINE_HTML
    assert ".fq-inner { width:100%; max-width:none; margin:0; }" in bpt.BASELINE_HTML
    assert "max-width:74ch" not in bpt.BASELINE_HTML
    assert "max-width:960px" not in bpt.BASELINE_HTML
    assert "max-width:780px" not in bpt.BASELINE_HTML
    assert "margin:12px 0; max-width:920px; }" not in bpt.BASELINE_HTML
    assert ".code-lines { overflow-x:auto;" in bpt.BASELINE_HTML
    assert ".c-ln { white-space:pre;" in bpt.BASELINE_HTML
