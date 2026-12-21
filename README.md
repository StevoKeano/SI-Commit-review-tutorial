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
| `--firstKchars` | `TUTORIAL_FIRST_K_CHARS` | Max chars of diff included in the overview/quiz digest (default: `7500`). `0` = unlimited. Truncates input; does not split files/hunks. |
| `--compact-digest` / `--no-compact-digest` | `TUTORIAL_COMPACT_DIGEST=1` | Compact overview/quiz digest: keeps `=== FILE ===`, `@@` hunk headers, and `+/-` lines; drops unchanged context/meta. Off by default. |
| `--digest-scan` | — | Dry run: print digest sizes + truncation report, then exit (no LLM, no writes). |
| `--include` / `--exclude` | — | Repeatable glob filters for changed files (scope hunks + digest to selected files). |
| `--list-files` | — | List changed files with `+/-` and estimated raw/compact digest chars, then exit. |
| `--suggest-splits` | — | Suggest file batches that fit a budget (measured compact/raw per batch), then exit. |
| `--split-budget` | — | Char budget for `--suggest-splits` (default: `--firstKchars` when >0, else `16000`). |
| `--num-ctx` | `TUTORIAL_NUM_CTX` | Model context window (tokens) for budget math. Auto-detected from Ollama (`/api/show`, `/api/ps`) when possible. |
| `--auto-budget` | — | Compute safe `firstKchars` from `num_ctx - max_tokens - overhead`. If it fits, keeps `0` (no truncation); if not, caps and warns to split. Explicit `--firstKchars` wins. |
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
| `TUTORIAL_NUM_CTX` | Override detected model context window (tokens) for `--auto-budget` |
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

## Context Limits, Truncation & Batching

Large commits can overflow an LLM context window. The generator has two different “limits”:

- **Input (overview/quiz digest)**: controlled by `--firstKchars` / `--compact-digest` / `--auto-budget`. This is what caused `HTTP 400 Bad Request` on a big commit when the full raw diff was sent.
- **Output (model response)**: controlled by `TUTORIAL_MAX_TOKENS` (default `8192`). Hitting this shows `Truncated at 8192` (or a schema error like missing `edgeCases` if JSON was cut mid-way).

What is compacted (and what is not):
- `--compact-digest` keeps all changed files/hunks represented as `=== FILE ===` + `@@` headers + `+/-` lines. It drops unchanged context and diff metadata.
- It saves little on mostly-new/added code (no context to drop). Example (a925b97, 14 files / 61 hunks / +2033 -25): raw `111,066` chars -> compact `99,132` (~10.7% smaller). `proactive_daemon.py` barely shrinks (`15,134 -> 15,029`) because it’s mostly additions.
- `--firstKchars` only caps/truncates the overview/quiz digest. **Section 3 “Show Me the Code” is not truncated by `firstKchars`** (it uses per-hunk batches).

### ctx sizing (rule of thumb)

`num_ctx` must fit: prompt/digest input + model output (`TUTORIAL_MAX_TOKENS`) + overhead. Rough safe char budget used by `--auto-budget`:

`budget_chars ~= (num_ctx - TUTORIAL_MAX_TOKENS - 1500) * 3.0 * 0.80 - overhead`

(Heuristic: tokenization varies by model/content; always confirm with `--digest-scan`.)

| num_ctx | max_tokens | safe digest budget (approx) | a925b97 compact (99,132 chars) |
| ---: | ---: | ---: | --- |
| 32768 | 8192 | ~50k chars | does **not** fit whole commit -> split into file batches |
| 65536 | 8192 | ~129k chars | fits (zero truncation) |
| 65536 | 16384 | ~109k chars | fits (more room for JSON output) |
| 131072 | 8192 | ~287k chars | fits easily |

Ways to “double” usable context:
- **Runtime/model load (fastest):** raise Ollama `num_ctx` (e.g. 32768 -> 65536 -> 131072) if VRAM allows. Re-scan after.
- **Quantization (more room, lower VRAM):** move from `f16`/`bf16` to `q8_0` or `q4_K_M` to free VRAM for larger `num_ctx` (quality tradeoff depends on model/task). Keep the same model family when possible and verify output quality.
- **Split the work (no quality/VRAM tradeoff):** generate multiple tutorials by file scope; gives zero truncation per batch.

### Dry-run workflow (what to look for)

Always scan before a real run. `--digest-scan` makes no LLM calls and writes no files.

```bash
# 1) Inspect files + estimated sizes (from git numstat)
python3 build_pr_tutorial.py --ref a925b97 --repo ~/dev/ContextCut-PRO --list-files

# 2) Suggest file batches for a budget (measured compact/raw per group)
python3 build_pr_tutorial.py --ref a925b97 --repo ~/dev/ContextCut-PRO \
  --compact-digest --num-ctx 32768 --auto-budget --suggest-splits

# 3) Scan a specific batch/scope (ground truth)
OLLAMA_NO_THINK=0 USE_REASONING_PARAMS=0 python3 build_pr_tutorial.py \
  --ref a925b97 --repo ~/dev/ContextCut-PRO --compact-digest --num-ctx 65536 --auto-budget \
  --include orchestrator.py --include coding_agent.py --digest-scan
```

What to look for:
- `[ctx] num_ctx=... max_tokens=...` — confirms the context/output budget assumptions.
- `[budget] ... fits ... using firstKchars=0` vs `exceeds budget ... setting firstKchars=... (truncation likely)`.
- `[digest] ... cap=... sent=... truncated=yes/no` — **this is the decision line**. For zero-truncation overview/quiz input, want `truncated=no`.
- `[split] ... groups=N` and each group’s `measured_compact=...` — use measured sizes (estimates are rough).

### When to split / when to use hunks

- **Whole commit fits (`truncated=no`, cap unlimited):** run once.
- **Whole commit does not fit:** split by file batches (`--include` per run, unique `--slug`, `--no-push` on all but last). Re-scan each batch.
- **A single file is bigger than the budget:** file-splitting is not enough; split by hunk range (planned: hunk-range selection). Workaround: raise `num_ctx`, or run with a safe cap and accept overview/quiz truncation (section 3 still shows full per-hunk code).
- **Output truncated (`Truncated at 8192`) but input fits:** raise `TUTORIAL_MAX_TOKENS` (e.g. 16384 at 64k/128k ctx) or split into smaller batches to reduce JSON size.

### Example: a925b97 (14 files, 61 hunks)

```bash
# Dry-run: 64k ctx fits whole commit (zero truncation)
OLLAMA_NO_THINK=0 USE_REASONING_PARAMS=0 TUTORIAL_MAX_TOKENS=16384 python3 build_pr_tutorial.py \
  --ref a925b97 --repo ~/dev/ContextCut-PRO --compact-digest --num-ctx 65536 --auto-budget --digest-scan
# -> [budget] ... fits ... firstKchars=0
# -> [digest] ... cap=unlimited sent=99132 truncated=no

# Dry-run: 32k ctx does NOT fit whole commit -> auto-caps, suggests splitting
python3 build_pr_tutorial.py --ref a925b97 --repo ~/dev/ContextCut-PRO \
  --compact-digest --num-ctx 32768 --auto-budget --suggest-splits
# -> budget~50671 ... groups=3 (measured ~39.2k / 45.5k / 14.5k compact)

# Generate one batch (repeat per group; unique slug; --no-push except last)
OLLAMA_NO_THINK=0 USE_REASONING_PARAMS=0 TUTORIAL_MAX_TOKENS=16384 python3 build_pr_tutorial.py \
  --ref a925b97 --repo ~/dev/ContextCut-PRO --date 2026-12-15 \
  --slug a925b97-p2-proxy-daemon --label "a925b97 part 2 - proxy/daemon/router" \
  --compact-digest --num-ctx 32768 --auto-budget --no-push \
  --include proactive_daemon.py --include qdrant_proxy_final.py --include tests/test_fast_router.py
```

Notes:
- `--auto-budget` is a heuristic; confirm with `--digest-scan`. If you pass `--firstKchars` explicitly, it is honored (not overridden).
- Non-Ollama endpoints: set `TUTORIAL_NUM_CTX`/`--num-ctx` manually (auto-detect is Ollama-specific).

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



