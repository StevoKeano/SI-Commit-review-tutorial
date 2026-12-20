# SI-Commit-review-tutorial

Generate interactive, standalone HTML code-review tutorials (with KaTeX, Three.js 3D visual support, mobile-friendly layout, and spaced-repetition quizzes) from any Git commit, commit range, or pull request.

Outputs are written to `<repo>/docs/<YYYY-MM-DD>-<slug>.html` and indexed in `<repo>/docs/tutorials.html`.

## Live Demo

**Live Tutorials:** [SI Commit Review Tutorials](https://stevokeano.github.io/SI-Commit-review-tutorial/tutorials.html)

**[Explore a Generated Tutorial: JEPA Visual Memory Inspector & Lazy Decode](https://stevokeano.github.io/SI-Commit-review-tutorial/2026-12-18-jepa-visual-memory.html)**

This standalone HTML walkthrough was generated directly from a real multi-commit range (`6bb146b~1..ea06763`) in [ContextCut-PRO](https://github.com/StevoKeano/ContextCut-PRO) covering the visual memory inspector, image upload controls, and lazy VLM decode endpoints.

* **Zero build step** — single self-contained HTML file with inline CSS, JS, and data.
* **Interactive review** — hunk-by-hunk briefings, before/after prose, KaTeX math, Three.js 3D support, and spaced-repetition quizzes.
* **Source file:** [`2026-12-18-jepa-visual-memory.html`](./2026-12-18-jepa-visual-memory.html)

## Usage

Run against any local Git repository:

```bash
python3 build_pr_tutorial.py --repo /path/to/repo --ref <sha-or-range> --slug <slug>
```
<img src="./docs/images/1.png" alt="Code review with quizzes" width="700" />

### Common Examples

```bash
# Public keyless gateway (Kilo AI free pool — no API key required)
# Note: free/anonymous endpoints may log prompts and can be slow on reasoning models.
# Only use on public repos with no secrets.
export TUTORIAL_BASE_URL="https://api.kilo.ai/api/gateway"
export TUTORIAL_MODEL="kilo-auto/free"
unset STRATA_API_KEY TUTORIAL_API_KEY

OLLAMA_NO_THINK=0 USE_REASONING_PARAMS=0 \
python3 build_pr_tutorial.py \
  --repo /path/to/repo \
  --ref <commit-sha|range|pr:num> \
  --firstKchars 0

# Single commit (preview locally without committing or pushing)
python3 build_pr_tutorial.py --repo ~/dev/my-repo --ref abc1234 --slug my-feature --no-push

# Commit range (inclusive of oldest commit)
python3 build_pr_tutorial.py --repo ~/dev/my-repo --ref abc1234~1..def5678 --slug combined-feature

# GitHub PR (requires `gh` CLI authenticated)
python3 build_pr_tutorial.py --repo ~/dev/my-repo --ref pr:42 --slug pr-42-review

# Force a clean rebuild (ignore cached JSON batches in /tmp/pr_tut_cache_<slug>)
python3 build_pr_tutorial.py --repo ~/dev/my-repo --ref abc1234 --slug my-feature --fresh

# Include the full diff without truncation (useful for large commits/PRs)
python3 build_pr_tutorial.py --repo /path/to/repo --ref <sha|range|pr:num> --firstKchars 0

# Override the automatic commit/PR date prefix
python3 build_pr_tutorial.py --repo /path/to/repo --ref <sha|range|pr:num> --date 2026-12-18
```
<img src="./docs/images/2.png" alt="Brief with quiz" width="700" />
### CLI Flags

| Flag | Env Var | Description |
| :--- | :--- | :--- |
| `--repo` | `TUTORIAL_REPO` | Target Git repository path (default: current directory) |
| `--ref` (or positional) | `TUTORIAL_REF` | Commit SHA, range (`A..B`), or `pr:<num>` (default: `HEAD`) |
| `--slug` | `TUTORIAL_SLUG` | Output filename slug |
| `--title`, `--label` | `TUTORIAL_TITLE` | Page title override |
| `--subtitle` | `TUTORIAL_SUBTITLE` | Page subtitle override |
| `--date` | `TUTORIAL_DATE` | `YYYY-MM-DD` filename prefix (default: today) |
| `--firstKchars` | `TUTORIAL_FIRST_K_CHARS` | `7500` | Max characters of the full diff included in the overview digest. Set to `0` for unlimited (no truncation). |
| `--no-push` | — | Write HTML locally without staging, committing, or pushing |
| `--fresh` | — | Ignore cached batch outputs and regenerate everything |

## LLM Configuration

Configure where the generator sends prompts using environment variables:

| Env Var | Description |
| :--- | :--- |
| `TUTORIAL_BASE_URL` | LLM server base URL (e.g. `http://localhost:11434` for local Ollama or a remote host) |
| `TUTORIAL_MODEL` | Model name (e.g. `qwen4-cc:latest`) |
| `TUTORIAL_API_KEY` | API key for authenticated/remote endpoints (falls back to `STRATA_API_KEY`) |
| `TUTORIAL_MAX_TOKENS` | Max output tokens per batch (default: `8192`) |
| `OLLAMA_NO_THINK` | Set `1` to disable thinking mode on Ollama models (default: `1`) |
| `USE_REASONING_PARAMS` | Set `1` to send reasoning parameters (auto-enabled if `:8081` is in `TUTORIAL_BASE_URL`) |

### Backend Examples

```bash
# Local Ollama
TUTORIAL_BASE_URL=http://localhost:11434 \
TUTORIAL_MODEL=qwen3-coder:30b \
python3 build_pr_tutorial.py --repo ~/dev/my-repo --ref HEAD --no-push

# Remote Ollama host on LAN
TUTORIAL_BASE_URL=[http://192.168.1.50:11434](http://192.168.1.50:11434) \
TUTORIAL_MODEL=qwen4-cc:latest \
python3 build_pr_tutorial.py --repo ~/dev/my-repo --ref HEAD --no-push

# OpenRouter / OpenAI-compatible endpoint (requires compatible chat completions path)
TUTORIAL_BASE_URL=[https://openrouter.ai/api/v1](https://openrouter.ai/api/v1) \
TUTORIAL_API_KEY=sk-or-... \
TUTORIAL_MODEL=anthropic/claude-sonnet-4 \
python3 build_pr_tutorial.py --repo ~/dev/my-repo --ref HEAD --no-push
```

> **Note:** CLI-only agents such as Claude Code (`claude -p`) are not HTTP endpoints and require a subprocess wrapper rather than `TUTORIAL_BASE_URL`.

## Caching & Resuming

Each validated LLM batch is cached under `/tmp/pr_tut_cache_<slug>/`. If a run fails partway through, simply re-run the exact same command **without** `--fresh` to resume from the failed batch.

## Inspiration & Credits

This tool was directly inspired by **Geoffrey Litt** (design engineer at Notion) and his talk at the AI Engineer conference (Design Engineering track), where he argued that humans still need to understand how AI-written code works—not just to verify correctness, but to **participate** creatively and avoid building up **cognitive debt**.

His `explain-diff` workflow and talk laid out the core ideas behind these generated tutorials:

* **Background & intuition before details** — teach the system and the mental model before showing raw diffs.
* **Literate code diffs** — ordered, prose-guided walkthroughs instead of a flat list of changed files.
* **Interactive figures & micro-worlds** — small simulations and visualizers that build intuition faster than static text.
* **Quizzes as a speed regulator** — spaced-repetition checks (inspired by **Andy Matuschak** and **Michael Nielsen**) to confirm you actually understand a change before moving on.
**[The awesome presentation by Litt](https://www.youtube.com/watch?v=WkBPX-oDMnA)**

Also referenced in the talk: **Margaret-Anne Storey** and **Simon Willison** (*cognitive debt*), **Seymour Papert** (*microworlds / "Mathland"*), and **Alan Kay** (*A Personal Computer for Children of All Ages*).

## Ugly CLI output example.
```bash
python3 scripts/build_pr_tutorial.py \
  --ref a925b97 \
  --slug hitl-routing-proactive-daemon \
  --title "JEPA Front-Door, HITL Gating, Fast Routing & Proactive Daemon" \
  2>&1 | tee /tmp/build_tut_hitl-routing-proactive-daemon.log
```

```text
Endpoint http://192.168.137.1:11434 | Model qwen4-cc:latest | Ref a925b97~1..a925b97 -> 2026-12-18-hitl-routing-proactive-daemon.html
Files: 14, Hunks: 61
  [01_overview] attempt 1/5...
    [100 tok, 30.5/s]
    [200 tok, 44.2/s]
    [300 tok, 51.8/s]
    [400 tok, 54.2/s]
    [500 tok, 58.5/s]
    [600 tok, 60.4/s]
    [700 tok, 62.7/s]
    [800 tok, 63.5/s]
    [900 tok, 64.6/s]
    [1000 tok, 66.5/s]
    [1100 tok, 68.1/s]
    [1200 tok, 69.1/s]
    [1300 tok, 68.7/s]
    [1400 tok, 67.6/s]
    [1500 tok, 67.1/s]
    [1600 tok, 66.8/s]
    [1700 tok, 66.6/s]
    [1800 tok, 66.6/s]
    [1900 tok, 66.2/s]
    [2000 tok, 64.8/s]
    [2100 tok, 64.6/s]
    [2200 tok, 64.3/s]
    [2300 tok, 64.6/s]
    [2400 tok, 63.9/s]
  [01_overview] PASS (37.7s)
  [02_f1_b1] attempt 1/5...
         ///////
    [1000 tok, 90.0/s]
    [1100 tok, 90.6/s]
    [1200 tok, 91.4/s]
  [02_f14_b1] PASS (13.7s)
  [03_final_quiz] attempt 1/5...
    [100 tok, 38.6/s]
    [200 tok, 55.2/s]
    [300 tok, 63.0/s]
    [400 tok, 68.0/s]
    [500 tok, 69.7/s]
    [600 tok, 64.6/s]
    [700 tok, 61.6/s]
    [800 tok, 61.2/s]
    [900 tok, 59.0/s]
    [1000 tok, 57.4/s]
    [1100 tok, 56.5/s]
    [1200 tok, 56.4/s]
  [03_final_quiz] PASS (22.7s)
[toc] Updated /home/steve/dev/ContextCut-PRO/docs/tutorials.html (3 items)
[git] Committed and pushed docs/2026-12-18-hitl-routing-proactive-daemon.html, docs/tutorials.html to origin/main
SUCCESS! Wrote /home/steve/dev/ContextCut-PRO/docs/2026-12-18-hitl-routing-proactive-daemon.html
```



