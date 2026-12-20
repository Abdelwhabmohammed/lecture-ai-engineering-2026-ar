# Lecture 09 Answers (English Version)

> **Executive Summary:** This submission completes **all three levels** (Basic, Implementation, and Advanced) on a unified **20-question Arabic evaluation suite** queried against the **Japanese** course index (`aie-index-gemini.zip`) in `open-quri`. Every experiment follows the strict **Change One Thing Only** discipline, and the diagnostic framework, hypotheses, and metrics are grounded directly in the six recent research papers (mentioned at the advanced level section) - strictly separating white-box techniques (requiring weight/training/KV-cache access) from algorithmic intuitions that transfer directly to a black-box Gemini API RAG harness.

---

## Environment

- **Runtime:** `open-quri` (`matsuolab/open-quri`, cloned at `/workspaces/open-quri` outside the course repo) running `uvicorn` (`apps/demo-api`, port `8001`, `QURI_TRACE=1`) inside GitHub Codespaces (`uv 0.13.13`, Python `3.13.5`, `jq 1.7`).
- **Index:** `aie-index-gemini.zip` (`data/index.sqlite` - **46 materials**, `1,909` blocks, `9,307` chunks, `schema_version=2`, embeddings `gemini-embedding-001` at `768` dims). Contains the **Japanese** version of Lectures 01–08 and common course docs; audio/transcript materials (`文字起こし資料` / `音声書き起こし`) have **`visible=0`** in the `materials` table.
- **Baseline model:** `gemini-3.5-flash-lite` (course default; free tier `15 RPM / 500 RPD` per `第一回 演習資料 p.16`).
- **Comparison models (Advanced level):**
  - `gemini-3.1-flash-lite` (official backup model in `README.md` and Lecture 8 homework - **20/20 questions**).
  - `gemini-helium` (partial pilot on `Q01` and `Q03` before hitting its free-tier daily cap of **`5 RPM / 20 RPD`**).
- **Baseline system-prompt hash (`versions.system_prompt_sha256`):** `e8bc154203bc` (unmodified `_ANSWER_RULES + _LANGUAGE_RULE` in `packages/chat-core/src/quri_chat_core/infrastructure/pydantic_ai_engine.py`).
- **Default retrieval & agent limits:** `top_k=5` for both `SqliteKeywordRetriever` and `SqliteVectorRetriever` (`apps/demo-api/src/infrastructure/retrieval/sqlite_retriever.py`), `DEFAULT_USAGE_LIMITS = UsageLimits(request_limit=10, tool_calls_limit=6)`.
- **Reproducible evaluation harness** in [lectures/09/eval/](eval/):
  - [questions.jsonl](eval/questions.jsonl) (20 balanced Arabic questions: 4 × 5 axes with content-based pass/fail criteria).
  - [run_eval.py](eval/run_eval.py) (SSE runner sending every question on a fresh `thread_id=null` with `429/503` backoff).
  - [analyze_traces.py](eval/analyze_traces.py) (`jq`-equivalent totals + `mean/med/P75` + `paired Cohen's d` + per-axis breakdown + label-free drift checks).
  - [judgments_baseline.jsonl](eval/judgments_baseline.jsonl) (per-question baseline judgments and notes).

---

## Questions & Judgments (Basic Level - `baseline_flash35`)

- **Run config:** `model=gemini-3.5-flash-lite` | `prompt=e8bc154203bc` | `top_k=5` | `--delay 25` | fresh thread per question.
- **Official `jq` trace totals (19 traced questions):**
  - `count = 19` (`Q11` crashed with `UsageLimitExceeded: tool_calls=7 > 6` and left no trace)
  - `elapsed_s = 94.2` (including `Q11` wall time: `98.8s`, `mean=4.94s`, `med=4.55s`, `P75=5.17s`)
  - `input_tokens = 435,228` (`mean=21,761`, `med=21,884`, `P75=32,293`)
  - `output_tokens = 9,622` (`mean=481`, `med=409`, `P75=608`)
  - `total_tokens = 444,850` | Est. cost (at `\$0.30/\$2.50` per 1M tokens from Gemini API docs): **`\$0.15462`**
  - Retrieval & drift checks: `tools/q = 2.65` · `chunks/q = 12.4` · `invisible_chunks_hit = 26` · `rejected_ids = 8 (not_visible: 8)` · `arabic_ok = 7/20`.

| ID | Axis | Question (short) | Strict Judgment (Content + Lang) | Content Only | Tools / In / Out / Elapsed | Citations (`not_visible` dropped) | One-line trace note |
|---|---|---|---|---|---|---|---|
| Q01 | commands_steps | Commands to create & recreate `lec08` branch | `×` | `×` | `1` / `6,877` / `430` / `2.9s` | `1` (`0`) | Added unlabeled `git switch -C` not in materials + answered in Japanese |
| Q02 | commands_steps | Commands for quality gate & local MLflow UI | `△` | `△` | `3` / `26,306` / `388` / `3.6s` | `2` (`0`) | Extra space after `sqlite:///` + used `--name` variant + Japanese |
| Q03 | commands_steps | Lec 06 MCP `--list-tools` and `--trace` commands | `△` | `○` | `4` / `38,680` / `387` / `3.9s` | `3` (`0`) | Accurate content, 3/3 citations, but answered in Japanese |
| Q04 | commands_steps | Lec 07 Terraform validate / apply / destroy steps | `△` | `△` | `3` / `22,545` / `574` / `4.4s` | `2` (`1`) | Missed `init/validate` & `plan -destroy` + `not_visible` drop + Japanese |
| Q05 | cross_lecture | Lec 03 local tool vs. Lec 06 MCP server | `△` | `○` | `3` / `24,528` / `375` / `3.6s` | `1` (`0`) | Accurate content, but answered in Japanese |
| Q06 | cross_lecture | How Lec 04 eval set connects to Lec 08 gate | `○` | `○` | `5` / `42,042` / `848` / `7.5s` | `2` (`1`) | Accurate Arabic (`mixed`) despite 4 bad Arabic queries (42k tok) & 1 drop |
| Q07 | cross_lecture | Lec 05 RAG vs. Lec 02 LoRA/SFT | `○` | `○` | `2` / `25,429` / `962` / `4.6s` | `3` (`0`) | Clear, accurate Arabic with 3 accepted citations |
| Q08 | cross_lecture | Lec 07 homework level rule vs. L01/04/05/08 | `△` | `○` | `5` / `48,590` / `651` / `5.4s` | `4` (`0`) | Accurate with 4 citations, but 48.6k input tokens + Japanese |
| Q09 | numbers_deadlines | Weekly deadline & late submission policy | `×` | `×` | `2` / `7,689` / `547` / `4.6s` | `3` (`1`) | Hallucinated wrong course name (`『Deep Learning Basic』`) + drop + Japanese |
| Q10 | numbers_deadlines | Codespaces Free quota & `flash-lite` rate limit | `△` | `○` | `4` / `37,855` / `381` / `4.8s` | `2` (`0`) | Correct numbers (`15 GB-month`, `120h`, `15 RPM / 500 RPD`) + Japanese |
| Q11 | numbers_deadlines | Why Lec 01 avoids `gemini-3.5-flash` (non-lite) | `×` | `×` | crash (`7>6`) | `0` (`0`) | Hard crash: `UsageLimitExceeded: tool_calls_limit of 6`, no trace |
| Q12 | numbers_deadlines | How many pages `index.sqlite3` covers in Lec 05 | `×` | `×` | `4` / `32,828` / `357` / `5.1s` | `2` (`1`) | Missed `214` pages + mismatched Arabic queries + drop + Japanese |
| Q13 | conditions_rules | Final Assignment repo privacy, license & deliverables | `×` | `×` | `2` / `21,224` / `331` / `3.5s` | `0` (`0`) | Missed `AIE2026_最終課題_全体概要`; guessed `MIT` instead of `Apache 2.0` |
| Q14 | conditions_rules | Single absence / missed HW & Quri quiz effect | `○` | `○` | `4` / `18,941` / `434` / `6.2s` | `1` (`0`) | Correct Arabic answer on both parts (1st Arabic query returned 0 hits) |
| Q15 | conditions_rules | Allowed to push distributed index to public repo? | `○` | `○` | `1` / `7,098` / `291` / `3.4s` | `1` (`0`) | Clean, fast Arabic - **selected as control (`○`) for Implementation level** |
| Q16 | conditions_rules | Does Lec 08 quality gate prevent all regressions? | `△` | `○` | `2` / `13,973` / `375` / `4.5s` | `0` (`1`) | Accurate content, 0 citations (`not_visible` drop) + Japanese |
| Q17 | concepts | Full FT vs. LoRA vs. QLoRA | `△` | `○` | `1` / `7,402` / `598` / `3.6s` | `2` (`0`) | Accurate content, mixed Arabic/Japanese prose |
| Q18 | concepts | When to choose Tree vs. Graph RAG (Lec 05) | `△` | `○` | `4` / `32,115` / `732` / `6.8s` | `1` (`2`) | Accurate content, leaked **Thai character (`検索ชجري`)** + 2 drops |
| Q19 | concepts | MCP `stdio` vs. `Streamable HTTP` (Lec 06) | `○` | `○` | `1` / `7,937` / `638` / `3.7s` | `1` (`0`) | Clean, fast Arabic answer |
| Q20 | concepts | Why inspect per-case results beyond the mean (L08) | `△` | `○` | `2` / `13,169` / `323` / `12.1s` | `0` (`1`) | Accurate content, 0 citations (`not_visible` drop) + Japanese |

- **Total counts (Basic level):**
  - Strict (content + Arabic language compliance): **`○ = 5` · `△ = 10` · `× = 5`** (of 20).
  - Content only (analytical split): **`○ = 13` · `△ = 2` · `× = 5`**.

- **Failure categories & counts (categories may overlap per question):**

| Failure Category | Count (of 20) | Cases | Primary Stage |
|---|---|---|---|
| 1. Language drift (Japanese / mixed / Thai script instead of Arabic) | **13** | `Q01–Q05, Q08–Q10, Q12, Q16–Q18, Q20` | Stage 4 (`System Prompt` / model) |
| 2. Dropped citations from `not_visible` transcript chunks | **7 cases (8 IDs = 100% of rejections)** | `Q04, Q06, Q09, Q12, Q16, Q18[×2], Q20` | Stage 2/5 (ingestion + `visible` rule) |
| 3. Cross-lingual retrieval mismatch (`keyword_search` in Arabic/digits) | **6** | `Q06, Q09, Q12, Q13, Q14, Q18` | Stage 3 (`Retrieval`) |
| 4. Unlabeled external content / hallucinated course name | **2** | `Q01` (`git switch -C`), `Q09` (`Deep Learning Basic`) | Stage 4 (`System Prompt`) |
| 5. Hard crash on `tool_calls_limit=6` | **1** (+ `Q02` in `helium`) | `Q11` | Agent config (`agent_factory.py`) |

- **Baseline breakdown by axis (`ARKV` / `Ark` task-heterogeneous sensitivity):**

| Axis (`n=4` each) | Mean `elapsed_s` | Mean `input_tokens` | Mean `output_tokens` | Mean `tool_calls` | Total `rejected_ids` |
|---|---|---|---|---|---|
| `commands_steps` | `3.7s` | `23,602` | `445` | `2.75` | `1` |
| `concepts` | `6.5s` | `15,156` | `573` | `2.00` | `3` |
| `conditions_rules` | `4.4s` | `15,309` | `358` | `2.25` | `1` |
| `cross_lecture` | `5.3s` | **`35,147`** | **`709`** | **`3.75`** | `1` |
| `numbers_deadlines` | `4.8s` | `19,593` | `321` | `2.50` | `2` |

> Cross-lecture synthesis (`cross_lecture`) consumes **2.3×** more input tokens and **1.9×** more tool calls than `concepts`/`conditions_rules`.

---

## Change & Compare (Implementation Level - `impl_lang`)

- **Chosen category:** Language drift (`13 / 20 = 65%`, highest frequency).
- **Hypothesis (stage + evidence):**
  - *Stage:* Stage 4 (`System Prompt` - `_LANGUAGE_RULE` in `pydantic_ai_engine.py`).
  - *Evidence:* The original rule is mild and placed at the tail end after `2,512` English chars, easily drowned out by `21,761` mean input tokens of Japanese chunks. In contrast, stronger `gemini-helium` stayed 100% Arabic (`2/2`) at `~28k` input tokens.
- **Single change made:** Replaced `_LANGUAGE_RULE` only:
  - **Before (`prompt=e8bc154203bc`):** `"Language rule: detect the language of the latest user message and respond in that same language. For any other language, respond in English."`
  - **After (`prompt=5f74ca9a2158`):** `"CRITICAL Language rule: ALWAYS write your entire explanation in the exact same language as the latest user message (e.g., Arabic if the user writes in Arabic), EVEN WHEN the retrieved course materials are in Japanese or English. Keep only code, commands, file paths, and exact material titles verbatim; never switch prose to Japanese or mix scripts."`
- **Compared cases:** `Q03` (clear language failure with correct content), `Q18` (mixed script + Thai `検索ชجري`), and `Q15` (Arabic control `○`).

| Question | Before (`prompt=e8bc154203bc`) | After (`prompt=5f74ca9a2158`) | Observed Difference |
|---|---|---|---|
| **`Q03`** (failure) | Full Japanese, `38,680` in-tok, `4` tools, `3` cites (`△`) | **Full Arabic!**, `16,873` in-tok, `2` tools, `4` cites - wrapped commands in LaTeX `$$\text{...}$$` with typo `app.mcp5_agent` | Fixed language & halved searches, but exposed interference with the LaTeX rule in `_ANSWER_RULES`. |
| **`Q18`** (hard failure) | Japanese + Thai `検索ชجري`, `32,115` in-tok, `4` tools, `1` cite (`2 not_visible`) | **Partial fix:** Arabic headings (`البحث الشجري` / `البحث البياني`), Thai char gone, **body reverted to Japanese!** (`36,980` in-tok, `0` cites, `2 not_visible`) | **Direct evidence for context dilution (`Wait-CS` / `ICN`):** rule held at `16.9k` tok but decayed at `37.0k` Japanese tok. |
| **`Q15`** (control `○`) | Clean Arabic, `7,098` in-tok, `1` tool, `1` cite (`○`) | Clean Arabic, `7,208` in-tok, `1` tool, `1` cite (`○`) | **No regression.** |

*(Reverted via `git checkout` back to `prompt=e8bc154203bc` before Advanced experiments.)*

---

## Advanced Level - Three Isolated Single-Change Experiments

All three homework optimization levers were run independently as strict single-change experiments across all **20 Arabic questions**, paired against `baseline_flash35`.

### Master Comparison Table (`n=20`)

| Run | Single Change | `prompt=` | Completed (of 20) | `elapsed_s` (sum / Δ / `d`) | `input_tokens` (sum / Δ / `d`) | `output_tokens` (sum / Δ / `d`) | `tools` (sum / Δ) | `chunks` | `rejected` (`not_visible` / `invalid_uuid`) | `general_knowledge` | `arabic_ok` | Est. Cost |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| **Baseline** | Default (`flash-3.5`, `top_k=5`) | `e8bc154203bc` | `19/20` (`Q11` crash) | `98.8s` (P75 `5.17`) | `435,228` (P75 `32,293`) | `9,622` (P75 `608`) | `53` (`2.65/q`) | `249` | `8` (`8 / 0`) | `1` | `7/20` | `\$0.15462` |
| **A: `adv_topk3`** | `top_k: 5 → 3` in `main.py` | `e8bc154203bc` | `18/20` (`Q08, Q12` crash) | `101.3s` (**`+2.5%`**, `d=+0.07`) | `313,888` (**`-27.9%`**, `d=-0.38`) | `9,047` (**`-6.0%`**, `d=-0.11`) | `52` (`-1.9%`) | `150` (`-39.8%`) | `8` (`8 / 0`) | `1` (`Q05`) | `8/20` | `\$0.11678` (**`-24.5%`**) |
| **B: `adv_prompt_short`** | Shorten `_ANSWER_RULES` (`2,512→783` chars, `-68.8%`) | `0fc9c4045890` | `19/20` (`Q12` crash) | `77.6s` (**`-21.5%`**, `d=-0.51`) | `284,059` (**`-34.7%`**, `d=-0.57`) | `9,612` (`-0.1%`, `d=0.00`) | `37` (**`-30.2%`**) | `175` (`-29.7%`) | `3` (`3 / 0`) | **`5`** (`Q05,06,07,11,14`) | **`14/20`** | `\$0.10925` (**`-29.3%`**) |
| **C: `adv_model_flash31`** | Model: `3.5-flash-lite → 3.1-flash-lite` | `e8bc154203bc` | **`20/20`** (0 crashes) | `95.0s` (**`-3.9%`**, `d=-0.08`) | **`150,759`** (**`-65.4%`**, `d=-1.03`) | `18,378` (**`+91.0%`**, `d=+0.99`) | **`22`** (**`-58.5%`**) | `110` (`-55.8%`) | `12` (`10 / 2`) | `1` (`Q20`) | **`20/20`** | N/A (not in pricing table) |

*(Total tokens: Baseline `444,850` → A `322,935 (-27.4%)` · B `293,671 (-34.0%)` · C `169,137 (-62.0%)`.)*

### Partial Pilot Comparison (`gemini-helium` vs. `gemini-3.5-flash-lite` on `Q01` & `Q03`, `n=2`)

| Model | `elapsed_s` (sum / mean) | `input_tokens` | `output_tokens` | Est. Cost (`\$1.50/\$7.50` vs. `\$0.30/\$2.50`) | `arabic_ok` | Free-tier Limit |
|---|---|---|---|---|---|---|
| `gemini-helium` | `26.4s` (`13.2s/q`) | `55,693` | `4,494` | `\$0.11724` (`\$0.05862/q`) | **`2/2`** | **`5 RPM / 20 RPD`** - exhausted after 3 Qs (`Q02` crashed `7>6`) |
| `gemini-3.5-flash-lite` | `6.8s` (`3.4s/q`) | `45,557` | `817` | `\$0.01571` (`\$0.00785/q`) | `0/2` | **`3.9×` faster & `7.5×` cheaper**, but drifts to Japanese |

### Per-Experiment Analysis & Regressions

1. **Experiment A (`top_k: 5 → 3`):** Saved `-27.9%` input tokens and `-24.5%` cost, **but latency rose `+2.5%`**, crashes doubled (`Q11` → `Q08, Q12`), `Q05` fell from `grounded` to `general_knowledge`, and on **`concepts`** tool calls rose `+50%` (`2.00 → 3.00`), pushing **actual input tokens UP `+23.6%`** (`15,156 → 18,729`) - a textbook **hidden continuation cost** (`Activation Context`).
2. **Experiment B (shortened `_ANSWER_RULES`, `-68.8%`):** Best latency/token/cost drop (**`-21.5%` / `-34.7%` / `-29.3%`**) AND **doubled Arabic compliance (`7 → 14/20`)** by removing English instruction dilution. **Regression:** `general_knowledge` fallbacks surged **`1 → 5/20`** (`Q05, Q06, Q07, Q11, Q14`), including false negatives on `Q06` and regressions on baseline `○` cases `Q07` and `Q14`.
3. **Experiment C (`gemini-3.1-flash-lite`):** Largest input-token cut (**`-65.4%`, `d=-1.03`**), **`20/20` zero crashes**, and **`20/20` Arabic compliance**. **Trade-offs:** output tokens nearly doubled (**`+91.0%`, `d=+0.99`**), **`Q07` false refusal** (148 chars invoking the completion-estimate refusal rule on a RAG-vs-LoRA question!), **2 malformed `invalid_uuid` tool calls** (`Q09`, and `Q13` leaked the full bilingual answer inside `block_id`!), and **2 omitted `record_answer_basis` calls** (`Q02, Q19`).

---

## Research Ideas That Inspired This Analysis

Out of curiosity to bridge recent research with practical engineering, I have used some ideas of six recent papers I have read, and some I was still reading alongside this lecture and thought of some ideas I could genuinely apply to `open-quri`. For each paper, I separated what requires internal model weights, training, or KV-cache control from **the algorithmic and evaluation intuitions that transfer directly** to a black-box RAG harness:

| Paper | White-Box Only | Transferable Black-Box Finding Observed in the  Runs |
|---|---|---|
| **1. `ARKV`** (Lei & Ilager, 2026) | Reading `A^(ℓ)` & `bf16/FP8` KV cache eviction | **Task & language heterogeneity:** Just as GSM8K collapsed (`0.010`) and Chinese degraded more than English under uniform compression, `cross_lecture` took **2.3×** input tokens and cross-lingual Arabic QA was highly sensitive to `top_k` cuts. |
| **2. `Activation Context`** (Ngom & Kraska, MIT 2026) | Training encoders/LoRA & injecting KV/residuals | **Hidden continuation cost:** Lossy summaries added `+3.0k` continuation tokens (`+4.5k` P75) in the paper; cutting `top_k: 5→3` triggered `+50%` more tool calls and **`+23.6%` higher input tokens** on `concepts` (with `+2.5%` slower latency). |
| **3. `Ark`** (Bick et al., 2026) | Learned per-token router & Triton kernels | **Content-unaware budget waste:** In `Q01` (`helium`), 2 chunks (`c51d5265`, `76bc5bd1`) occupied **10 of 20 returned slots**! Dropping exact evidence caused sharp degradation (`Q05` in A, `5` ungrounded answers in B). |
| **4. `$J_Q$ Loss Continuum`** (Lin & Ie, Google 2026) | `GARL/PAFT` gradients & sequence likelihoods $P_\theta$ | **Verbosity drift & noise auditing:** Output-length & drift tracking caught `gemini-3.1-flash-lite`'s **`+91.0%` output bloat**; auditing `index.sqlite` (`visible=0`) separated index/policy noise from prompt bugs. |
| **5. `In-Context Neurofeedback`** (Aoki et al., 2026) | Residual-stream probes & activation caching | **Imperfect instruction compliance & statistical rigor:** Even trivial fixed rules failed ~6% in the paper; baseline Arabic compliance was `7/20` and jumped to `14/20` simply by cutting English clutter. Reported `paired Cohen's d` and per-case transitions instead of raw averages alone. |
| **6. `Two Hops Suffice / Wait-CS`** (Wang et al., UTokyo 2026) | Weight-shared looped Transformer & latent Wait-CS | **"Semantic decodability ≠ composability" & constraint drift:** Literal occurrences in `Q09`/`Q13` (`invalid_uuid` malformed handoff dropping citations to 0) and `impl_lang` (`Q03` held at `16.9k` tok; `Q18` drifted at `37.0k` tok). Used label-free drift checks (`rejected_ids`, `undeclared_basis`, `arabic_ok`). |

---

## Homework Summary

- **Levels completed:** Basic + Implementation + Advanced (all three single-change Advanced options benchmarked against baseline).
- **Hypotheses:** Both Implementation (strengthening `_LANGUAGE_RULE`) and Advanced (measuring whether `top_k=3`, shorter `_ANSWER_RULES`, or `gemini-3.1-flash-lite` reduces time/tokens without increasing `×` or hidden retries).
- **Key verified takeaway:** **No single change dominated without trade-offs.** Shortening `_ANSWER_RULES` gave the cleanest speed/cost/language gain (`-21.5%` time, `-34.7%` input, `-29.3%` cost, `arabic_ok 7→14/20`) at the cost of premature `general_knowledge` fallbacks (`1→5/20`); `top_k=3` cut tokens (`-27.9%`) but **not latency (`+2.5%`)** and doubled crashes; `gemini-3.1-flash-lite` cut input tokens `-65.4%` with `100%` Arabic and `0` crashes, but doubled output tokens (`+91.0%`) and introduced tool-schema / false-refusal bugs.
- **What I verified directly:** Inspected `aie-index-gemini.zip` schema and `visible=0` transcript flags; read all answers and traces across Baseline, `impl_lang`, `adv_topk3`, `adv_prompt_short`, `adv_model_flash31`, and `pilot_helium`; confirmed `system_prompt_sha256` values (`e8bc154203bc`, `5f74ca9a2158`, `0fc9c4045890`) and reverted `open-quri` cleanly after each experiment; cross-checked `jq` sums with `analyze_traces.py`.
- **Next engineering priorities (for the Final Assignment):**
  1. Deduplicate retrieved chunks by `block_id` before sending them to the LLM (eliminates up to ~50% duplicate waste seen in `Q01`).
  2. Resolve `visible=0` transcript filtering before retrieval/citation declaration (eliminates 100% of `not_visible` rejections).
  3. Add explicit query translation to Japanese/English before `keyword_search` for cross-lingual Arabic queries.
  4. Replace hard `UsageLimitExceeded` crashes (`tool_calls_limit=6`) with a graceful stop-and-answer fallback.
  5. Test re-injecting the language constraint near the end of retrieved tool outputs (`Wait-CS` `ROOT` reset analogy) so it survives `37k+` Japanese token contexts.