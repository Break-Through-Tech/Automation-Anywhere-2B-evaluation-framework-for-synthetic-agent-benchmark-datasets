# Measuring the Quality of Synthetic Agent Benchmarks: An Evaluation Framework for Automation Anywhere

An evaluation framework that scores agent benchmark datasets on **correctness** and **tool usage diversity**, and
validates both metrics by injecting known defects. We built it with **Automation Anywhere** in the
**Break Through Tech AI Studio** (Fall 2026) and applied it to Automation Anywhere's synthetic enterprise
benchmark and to the public **τ²-bench** benchmark.

---

### 👥 **Team Members**

| Name | GitHub Handle | Contribution |
|------|---------------|--------------|
| Anderson Chan | [@TheAndyPi](https://github.com/TheAndyPi) | Correctness validation harness with partial-credit scoring, τ²-bench and synthetic adapters, Markdown/JSON reporting, and the benchmark validation notebook |
| Andrei Dominic Magno | [@andreimagn0](https://github.com/andreimagn0) | Deterministic correctness audit (schema, signature, reference, and output checks), migration to `uv` and Python 3.13, and package configuration |
| Anilov Villanueva | [@PaoloAJ](https://github.com/PaoloAJ) | Correctness validation design (corruption-injection approach), τ²-bench correctness runs and comparison plots, and project documentation |
| Brandon Jaipersaud | [@Brandon-J23](https://github.com/Brandon-J23) | First implementation of the tool usage diversity metric (normalized Shannon entropy over a fixed tool inventory) |
| Cailan Jeremiah-Barry | [@CailanJB](https://github.com/CailanJB) | LLM-as-a-judge correctness rubric and scorer integration, judge runs on all synthetic domains and τ²-bench, first deterministic correctness script, and the validation approach write-up |
| Jonathan Martin | [@jsm24c](https://github.com/jsm24c) | Perturbation validation and command-line summary for tool usage diversity |
| Salma Mohammad | [@SalmaM04](https://github.com/SalmaM04) | Validation tests and analysis configuration for tool usage diversity, and τ²-bench diversity plots |

The whole team did the literature review, chose the two metrics, and defined them formally.

---

## 🎯 **Project Highlights**

- Built a **two-metric evaluation framework** for agent benchmarks. *Correctness* uses a deterministic Python audit
  (4 checks) with an LLM-as-a-judge rubric (4 semantic dimensions). *Tool usage diversity* is the normalized Shannon
  entropy of reference tool calls.
- **Validated correctness on 4,725 corrupted task evaluations.** Every injected defect lowered the score and was
  caught by the intended check. The deterministic evaluator produced zero false alarms on 60 constructed clean controls.
  Tool usage diversity fell to zero in every domain when restricted to one tool.
- **Scored 342 benchmark tasks in the dataset comparison**, covering 278 τ²-bench tasks in 3 domains and 64 synthetic
  tasks in 7 domains. The comparison used benchmark definitions and reference tool calls and required no agent execution.
- **The LLM judge found the largest correctness gap.** τ²-bench scored **83.9%** and the synthetic dataset scored
  **57.5%**. Deterministic correctness scores were closer at **98.2%** and **94.5%**. Synthetic defects included
  outcomes the tools could not produce, skipped policy steps, and placeholder data.
- **Made the deterministic experiments reproducible** with a locked environment, seeded runs, and SHA-256 input
  fingerprints. The figure script reads saved LLM judgments and regenerates the figures below.

---

## 👩🏽‍💻 **Setup and Installation**

### Prerequisites

- Python **3.13** and [`uv`](https://docs.astral.sh/uv/) (`brew install uv` or `pip install uv`)
- Git
- *(Optional)* An OpenAI-compatible API key, needed only to re-run the LLM judge

### 1. Clone and install

```bash
git clone https://github.com/Break-Through-Tech/Automation-Anywhere-2B-evaluation-framework-for-synthetic-agent-benchmark-datasets.git
cd Automation-Anywhere-2B-evaluation-framework-for-synthetic-agent-benchmark-datasets
uv sync --locked --extra tau2 --extra notebook   # core + τ²-bench integration + Jupyter
```

The `tau2` extra installs τ²-bench pinned to [commit `5ade54e` of the τ²-bench repository](https://github.com/sierra-research/tau2-bench/commit/5ade54e282a4555e4d6c52d6b9b861ea8872afa6). To load its task data, clone the same revision next
to this repository:

```bash
git clone https://github.com/sierra-research/tau2-bench.git ../tau2-bench
git -C ../tau2-bench checkout 5ade54e282a4555e4d6c52d6b9b861ea8872afa6
export TAU2_BENCHMARK_ROOT="$(cd ../tau2-bench && pwd)"
```

### 2. Access the datasets

- **Synthetic dataset:** already in [`data/`](data/). There is one folder per domain, each holding `test_cases.json`,
  `test_cases.py`, and `agent_definition.yaml`.
- **τ²-bench:** loaded from the checkout above. Our scripts only *read* it; nothing is modified.

### 3. Run the correctness metric

```bash
# Built-in demo: no datasets or API keys needed (~seconds)
uv run --no-sync python -m validation.correctness_checker --demo --output output/demo-validation

# Deterministic audit of all synthetic domains, printed to the terminal
uv run --no-sync python correctness_op/deterministic_audit.py --data-dir data --details

# One synthetic domain, with corruption validation
uv run --no-sync python -m evaluation.synthetic --dataset data/banking_customer_onboarding \
  --validate-corruptions --output output/synthetic-banking

# One τ²-bench domain (retail, airline, or telecom), with corruption validation
uv run --no-sync python -m evaluation.tau2 --benchmark-root "$TAU2_BENCHMARK_ROOT" \
  --domain retail --validate-corruptions --output output/tau2-retail
```

Each run writes `report.md` (human-readable), `report.json` (full per-task evidence), `summary.csv`, and
`manifest.json` (input hashes). Exit codes: `0` passed, `1` validation failed, `2` experiment error, `3` inconclusive.

### 4. Run the LLM judge (optional, makes paid API calls)

Create a `.env` file in the repository root (it is git-ignored):

```bash
OPENAI_API_KEY=your_key
JUDGE_MODEL=gpt-6-luna        # or MODEL_NAME; defaults to GPT-6 Luna
# JUDGE_BASE_URL=...          # optional OpenAI-compatible endpoint
```

```bash
uv run --no-sync python -m validation.llm_judge_validation --tau-root "$TAU2_BENCHMARK_ROOT" \
  --limit 1 --output output/llm-judge   # --limit 0 = every task; --controls-only = fixtures only
```

### 5. Reproduce the README figures and notebooks

```bash
uv run --no-sync python docs/make_readme_figures.py --tau2-root "$TAU2_BENCHMARK_ROOT"   # ~5 min, no API calls
uv run --no-sync jupyter lab notebooks/correctness_validation.ipynb
```

### 6. Run the tests

```bash
uv run --no-sync python -m unittest discover -s validation -p 'test_*.py'
```

The real-tool τ²-bench tests run only when `TAU2_BENCHMARK_ROOT` is set; otherwise they are skipped explicitly.
To clean up generated outputs and caches, run `make clean` (preview first with `make -n clean`).

### Repository structure

```text
├── data/                      Automation Anywhere synthetic dataset (7 domains) + agent runner
├── correctness_op/            Deterministic correctness audit and original LLM-judge scorer
│   ├── deterministic_audit.py
│   ├── llm_judge.py
│   └── llm_judge_plots.ipynb
├── evaluation/                Metric implementations behind one evaluator interface
│   ├── synthetic.py           Static (AST) reader + deterministic checks for synthetic tasks
│   ├── tau2/                  τ²-bench adapter, real-tool replay evaluator, recorded-run evaluator
│   ├── llm_judge.py           Semantic correctness judge (4-dimension rubric)
│   └── tool_usage_diversity.py
├── validation/                Corruption-injection harness, reporting, and unit/integration tests
├── notebooks/                 Benchmark validation report and tool-diversity notebook
├── llm_synthetic_results/     Saved LLM-judge scores for each synthetic domain
├── docs/                      README figures and the script that regenerates them
├── pyproject.toml, uv.lock    Locked Python 3.13 environment
└── Makefile                   Cleanup targets
```

---

## 🏗️ **Project Overview**

**Program context.** Break Through Tech AI Studio pairs student teams with industry partners on real machine learning
problems. Our host company, **Automation Anywhere**, is a leader in robotic process automation and AI agents. Our
Challenge Advisor was Sandra Wang.

**Objective and scope.** Companies increasingly build *synthetic* benchmarks: LLM-generated tasks, tools, and expected
outcomes used to test AI agents before deployment. A benchmark is only useful if its tasks are correct and exercise a
realistic range of behavior; otherwise, agents get rewarded or penalized for the wrong reasons. Our goal was to design
an evaluation framework that:

1. **Defines and operationalizes two dataset-quality metrics**: correctness and tool usage diversity;
2. **Validates** each metric by showing it responds correctly to known, injected defects;
3. **Applies** both metrics to Automation Anywhere's synthetic dataset and to τ²-bench, a carefully curated public
   benchmark used as a reference point; and
4. **Reports** each dataset's strengths and weaknesses clearly enough for someone new to either dataset.

We evaluated **datasets, not agents**: the framework reads task definitions, tools, and reference solutions, and does
not run an agent.

**Why it matters for the business.** Automation Anywhere uses benchmarks like these to decide which agents and
prompts are ready for customers. A defective test case can hide a real failure or make a correct agent look broken.
For example, an expected outcome might contradict the policy, or a mock tool might return the same record for every
request. Our framework gives Automation Anywhere an automated, reproducible quality gate. They can run it on each new
batch of synthetic tasks, get the specific tasks and checks that failed, and fix the generator before the data is
used to judge agents.

---

## 📊 **Data Exploration**

### Datasets

| | Synthetic dataset (Automation Anywhere) | τ²-bench (Sierra Research) |
|---|---|---|
| **Source** | Provided by Automation Anywhere, in [`data/`](data/) | [sierra-research/tau2-bench](https://github.com/sierra-research/tau2-bench) at commit `5ade54e` |
| **Domains** | Banking (account deposits, customer onboarding, fraud monitoring), healthcare (patient onboarding, prior authorization), insurance claims intake, manufacturing purchase-to-pay | Retail, airline, telecom customer service |
| **Size** | 64 test cases across 7 domains (6–13 per domain), about 270 KB of task JSON | 278 tasks in the base splits: 114 retail, 50 airline, 114 telecom |
| **Structure** | Per domain: `test_cases.json` (input, milestones, expected outcome), `test_cases.py` (mock tools + reference tool calls), `agent_definition.yaml` (role, policies, tool list), and a `SEED_PROMPT.md` used to generate them | Per domain: JSON tasks with user scenario, reference actions, and environment assertions; a policy document; a real Python tool implementation; and an entity database (users, orders, reservations, lines) |
| **Tool execution** | Mock tools with hard-coded responses | Real tools that read and write a database |

![Tasks per domain and reference tool calls per task](docs/images/dataset_overview.png)

*Figure 1. The synthetic domains are small (6–13 tasks), and each task scripts a long, fixed workflow (median 7–9
tool calls). τ²-bench has about 4× as many tasks, and they are shorter and more varied: airline and telecom tasks
often need only 1–2 calls, while retail tasks go up to 13. This difference in length explains the diversity results
below.*

### Preprocessing and assumptions

- **No data was altered on disk.** Inputs are read as-is and fingerprinted with SHA-256, so every report can be
  traced to the exact files it scored.
- **Static parsing of synthetic Python.** `test_cases.py` imports an LLM client at load time, so we parse it with
  Python's `ast` module rather than importing it. Reference calls, tool signatures, and mock return values are
  extracted without running anything.
- **Matching JSON to Python.** Each JSON task is paired with its Python test class by a unique ID, and otherwise by
  an exact unique title. Ambiguous matches are rejected rather than guessed. The JSON and Python IDs differ for 47 of
  the 64 tasks, so most pairs are matched by title.
- **τ²-bench base split only.** We used the `base` split for comparable runs; telecom's larger 2,285-task `full`
  split is supported but excluded from the headline numbers.
- **Fixed tool inventory.** Diversity is computed against each domain's complete declared tool list, including unused
  tools, plus the four shared system tools (`SUCCESS`, `FAILED`, `CANCELLED`, `HUMAN_IN_THE_LOOP`) for synthetic
  domains. Only calls made by the assistant are counted for τ²-bench.

### EDA insights

- **The synthetic tasks follow templates.** Most domains have one or two test cases per workflow (`W1`–`W8`), and each
  reference solution calls almost every tool in the domain. This raises diversity scores without adding real variety
  (Figure 5).
- **The mock tools ignore their inputs.** In banking fraud monitoring, `retrieve_transaction_details` returns
  transaction `TX-998877` in 12 of 13 tasks, while the milestones expect `TX-10001`, `TX-20002`, and so on. The
  expected outputs therefore can't be reproduced from the tools.
- **τ²-bench supports reference replay.** Real tools and a database let us execute reference calls and check final
  states when executable outcome assertions are available.

---

## 🧠 **Model Development**

Our "model" is a measurement pipeline rather than a trained predictor: two metrics, a validation harness, and adapters
that put both datasets into one format. No model was trained or fine-tuned. The LLM judge is used zero-shot with a
fixed rubric.

### Why these metrics and methods

- **Correctness** was chosen because a benchmark with wrong labels produces wrong conclusions about agents, and the
  synthetic data is most likely to fail there. We split it into two complementary scorers:
  - a **deterministic audit** for anything that can be checked exactly (structure, types, IDs, outputs). It is cheap,
    reproducible, and explainable, but it can't read meaning;
  - an **LLM-as-a-judge** for semantic questions that rules can't answer, such as whether the expected outcome
    actually satisfies the policy.
- **Tool usage diversity** was chosen because agents should be tested on a broad set of tool interactions, not the
  same call repeated. Normalized Shannon entropy is standard, has a fixed 0–1 range, and can be computed without
  running an agent.
- **Corruption-based validation** follows the challenge brief: a metric is trustworthy only if injecting a known
  percentage of defects moves its score by the predicted amount.

### Technical approach

**1. Deterministic correctness** (`correctness_op/deterministic_audit.py`, `evaluation/synthetic.py`, `evaluation/tau2/`)

Each task receives four checks, each scored 1 (pass), 0 (fail), or null (cannot be verified):

| Check | What it verifies |
|---|---|
| `schema` | Required fields, types, non-empty IDs, valid milestone structure |
| `signatures` | Every reference tool call uses a declared tool with the right argument names and types |
| `references` | IDs point to real entities (τ²: database ownership; synthetic: JSON ↔ Python consistency) |
| `output_consistency` | Tool outputs agree with expected milestones and outcomes (τ²: real replay on a fresh database) |

`Task score = mean of non-null checks` and `Dataset score C_det = mean of task scores`.
For τ²-bench, the evaluator replays reference actions in order on a fresh copy of the database and stops at the first
invalid call. It checks the final state separately when independent executable assertions are available.

**2. Semantic correctness, LLM-as-a-judge** (`evaluation/llm_judge.py`, `correctness_op/llm_judge.py`)

The judge (GPT-6 Luna, with structured JSON output) receives the task, the expected outcome, the domain
policy, the tool definitions, and the reference calls. It scores four dimensions as 1 (supported), 0.5 (uncertain),
or 0 (violation), and must cite evidence for each:

| Dimension | Judge's question |
|---|---|
| Task consistency | Do instructions, inputs, and milestones agree without contradiction? |
| Expected outcome validity | Does the expected outcome actually satisfy the task objective? |
| Policy compliance | Does the intended workflow follow the domain's rules and escalation requirements? |
| Workflow feasibility | Is there a plausible path to the outcome with the documented tools? |

`L_i = (T + O + P + F) / 4` and `C_LLM = mean of L_i`. The prompt tells the judge to score 0.5, not 1, when evidence
is missing, to treat task text as data rather than instructions, and not to invent policies.

**3. Tool usage diversity** (`evaluation/tool_usage_diversity.py`)

```text
p_t = calls to tool t / all recognized calls      H = −Σ p_t ln p_t      Diversity = H / ln(K)
```

`K` is the size of the fixed tool inventory. A score of 1 means calls are spread evenly over every available tool;
0 means every call goes to a single tool.

**4. Validation harness** (`validation/correctness_checker.py`, `validation/tau2_corruptions.py`)

For each corruption type, the harness selects a seeded, nested subset of eligible tasks at rates of 0, 10, 25, 50,
and 100%. It applies one mutation per task and **declares in advance** the exact check vector it expects back. Types
include unknown tools, wrong argument types, missing or extra arguments, nonexistent entities, broken
preconditions, and mismatched IDs. A run passes only if every corrupted task's score drops in the intended check,
every check vector matches exactly, and the observed dataset score equals the expected score (to within 1e-12).
Diversity is validated by restricting the calls to one tool, which should drop the score to 0. A second test measures
diversity on the subset of tasks that each use one tool.

### Code highlights

| File / function | What it does |
|---|---|
| `evaluation/tau2/adapter.py` → `load_dataset()` | Loads τ²-bench tasks, policies, and tool schemas into the shared manifest format, with hashes |
| `evaluation/tau2/evaluator.py` → `evaluate()` | Replays reference actions with real tools on an isolated database and scores the four checks |
| `evaluation/synthetic.py` → `load_dataset()`, `evaluate()` | Parses synthetic JSON/YAML/Python statically and scores the four checks |
| `correctness_op/deterministic_audit.py` | Stricter standalone audit that simulates mock-tool return values to check outputs against milestones |
| `evaluation/llm_judge.py` → `Judge`, `parse_judgment()` | Builds evidence-only prompts and validates the judge's 0 / 0.5 / 1 structured output |
| `validation/correctness_checker.py` → `run_experiment()` | Core corruption experiment: seeded selection, expected vs. observed scores, detection rates |
| `validation/tau2_corruptions.py` → `build_corruption_manifest()` | Builds τ²-bench mutations from the real tool contracts, plus 20 clean control tasks per domain |
| `evaluation/tool_usage_diversity.py` → `calculate_diversity()`, `validate_perturbations()` | Entropy metric and its single-tool perturbation tests |
| `validation/reporting.py` | Turns results into `report.md`, CSV summaries, and terminal tables |
| `docs/make_readme_figures.py` | Runs every evaluation and regenerates the figures in this README |

---

## 📈 **Results & Key Findings**

### Summary

Tool usage diversity is averaged across
domains. Correctness scores average the scored tasks.

| Dataset | Tasks | Deterministic correctness | Tasks with no failed checks | LLM-judge correctness | Mean tool usage diversity | Deterministic validation |
|---|---:|---:|---:|---:|---:|---|
| τ²-bench (3 domains) | 278 | **98.2%** | 94.6% | **83.9%** (278 tasks) | **0.67** | 3 / 3 PASS |
| Synthetic (7 domains) | 64 | **94.5%** | 78.1% | **57.5%** (63 tasks) | **0.87** | 7 / 7 PASS |

A task can have no failed checks while some checks are unavailable. The results presented use the
`tau2-1.0` prompt for τ²-bench and prompt version `1.0` for the synthetic dataset.
[Archived τ²-bench results and run metadata](https://github.com/Break-Through-Tech/Automation-Anywhere-2B-evaluation-framework-for-synthetic-agent-benchmark-datasets/tree/13c51df8523f4af133c7cfdfe6ab162f9583afbe/llm_t-bench_results) ·
[Saved synthetic judgments](llm_synthetic_results/)

### 1. Deterministic checks catch the injected defects

![Expected vs observed scores under corruption](docs/images/corruption_validation.png)

*Figure 2. Each line is one of the 7 corruption types injected into τ²-bench at 0–100% of eligible tasks. The gray
lines are the expected scores and the orange dots are the observed scores. They agree at every tested rate.
The same held across the 7 synthetic domains, which each used 4 corruption types.*

Slide 18 reports **4,725 corrupted task evaluations across 10 distinct defect types**. That total includes 3,800
evaluations across the 10 benchmark-domain runs, 777 from the constructed control campaigns, and 148 from the harness
demo. Every injected defect lowered the score and was caught by the intended check. The deterministic evaluator
produced **0 false alarms on 60 constructed clean controls**.

### 2. Both datasets score highly on deterministic correctness

![Deterministic correctness by domain](docs/images/deterministic_correctness.png)

*Figure 3. The solid bars show the mean task score. The hatched bars show the share of tasks with no failed check.
τ²-bench airline and telecom had no failed checks, with all four checks evaluated for 41 of 50 airline tasks and
71 of 114 telecom tasks. Of the 15 retail tasks with failed checks, 5 reference
products or orders that don't exist in the database, 8 fail with "User not found", and 2 break a tool precondition
(exchanging an undelivered order, or an insufficient gift-card balance). Synthetic healthcare prior authorization
(33% of tasks clean) and banking customer onboarding (50%) have the most signature defects: reference calls pass
objects that don't match the declared types (for example, `clinical_data` that isn't a `ClinicalDocumentationResult`)
or a `customer_id` that isn't a string. The bars use static checks for the synthetic dataset and real tool replay
for τ²-bench.*

The standalone synthetic audit also checks predicted mock responses against expected outputs. It scores the synthetic
set **84.1%**, with banking fraud monitoring at **75%** because each task has at least one output mismatch.

### 3. The LLM judge finds semantic problems that rules cannot

![LLM judge results on the synthetic dataset](docs/images/llm_judge_synthetic.png)

*Figure 4. Mean semantic correctness ranges from 47.5% (insurance claims) to 80.4% (banking deposits). Across 252
synthetic judgments, 156 (62%) were uncertain and 29 (11.5%) were violations. Policy compliance accounted for the
largest share of violations (14 of 29). Examples include scoring alerts before the required fraud-database check
and creating claims without checking coverage.*

**25 of 63** synthetic tasks were uncertain on all four dimensions.
The largest gaps were workflow feasibility (**0.97 vs. 0.58**) and expected outcome validity (**0.90 vs. 0.55**),
with τ²-bench listed first. Policy compliance scored lowest in both datasets.

### 4. Tool usage diversity behaves correctly but does not reflect quality on its own

![Tool usage diversity](docs/images/tool_usage_diversity.png)

*Figure 5. Restricting the data to a single tool drops every domain to 0.00, and keeping only single-tool tasks
lowers each τ²-bench score. Synthetic domain scores average **0.87** (range 0.86–0.90), and τ²-bench domain scores
average **0.67** (range 0.52–0.81). Scripted synthetic workflows tend to spread calls across most of the available
tools. In τ²-bench, most telecom tasks use a single call.

### Against the challenge's success criteria

| Criterion | Result |
|---|---|
| Discriminative power | LLM-judge correctness showed the largest gap (83.9% vs. 57.5%). Both datasets scored highly on deterministic checks (98.2% vs. 94.5%). Synthetic data had higher tool usage diversity (0.87 vs. 0.67). |
| Score-to-reality alignment | Deterministic reports identify specific failed checks. Semantic scores also reflect cases where the available evidence was insufficient. |
| Metric validation | All 10 benchmark-domain deterministic runs passed, and diversity dropped to zero in all single-tool tests. |
| Actionable reporting | ✅ Per-task `report.md` files list the failing task, check, and evidence. |
| Reproducibility | ✅ Seeded deterministic runs produce byte-identical reports with a locked environment and hashed inputs. |

---

## 💬 **Discussion and Reflection**

**What worked.**
- *Declaring expected results before corrupting.* Each mutation declares the exact check vector it should produce,
  not just "the score should go down". A defect caught by the wrong check, or an average that happens to match,
  therefore still fails validation.
- *Executing τ²-bench rather than reading it.* Real tool replay turned "looks plausible" into "provably runs," and
  surfaced 15 retail tasks with missing entities or failing preconditions.
- *Separating the two correctness scorers.* The deterministic audit and the LLM judge disagree in useful ways.
  Banking fraud monitoring passes the static checks in the shared evaluator. The standalone audit found mock output
  mismatches, and the judge assigned 13 violations across the four rubric dimensions.

**What didn't work, and why.**
- *Comparing synthetic and τ²-bench evidence.* Synthetic tasks have mock tools and no database, so they can only be
  checked statically. We keep their scores separate and label them, but the 98.2% vs. 94.5% comparison is not
  strictly like for like.
- *The LLM judge is cautious and costly.* The later `semantic-correctness-v3` pilot judged one task per domain,
  averaging 50.0% on 3 τ²-bench tasks and 21.4% on 7 synthetic tasks. These are sample means. The newer judge
  passed all three clean controls and failed the overall control experiment because it sometimes penalized additional
  dimensions. [Validation notebook](notebooks/correctness_validation.ipynb)
- *Diversity as a quality signal.* Normalized entropy measures spread, not coverage of realistic scenarios. Long,
  scripted synthetic workflows inflate it, so it should not be read as "higher is better" across datasets.

---

## 🚀 **Next Steps**

- **Add human-reviewed labels** for a sample of original tasks, so we can report true false-positive rates instead of
  relying only on constructed controls.
- **Improve the diversity metric**: normalize by task length, add *tool-sequence* diversity (distinct call orderings),
  and add scenario coverage, so that long scripted workflows are not rewarded.
- **Give the synthetic dataset executable state**: generate a small entity database and input-dependent mocks, so the
  same replay-based checks used for τ²-bench apply to both datasets.
- **Package the framework as a CI quality gate** for Automation Anywhere's synthetic-data generator, so that failing
  tasks are flagged before they ever reach an agent evaluation.

---

## 📝 **License**

The synthetic dataset in `data/` belongs to Automation Anywhere and was provided for this program; it is not licensed
for reuse. No open-source license has been chosen for the evaluation code, so all rights are reserved by the authors
and Automation Anywhere unless they decide otherwise. τ²-bench is used under its own
[MIT License](https://github.com/sierra-research/tau2-bench/blob/main/LICENSE).

---

## 📄 **References**

- Barres, V., et al. *τ²-Bench: Evaluating Conversational Agents in a Dual-Control Environment.* 2025.
  [arXiv:2506.07982](https://arxiv.org/abs/2506.07982) · [code](https://github.com/sierra-research/tau2-bench)
- Yao, S., et al. *τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains.* 2024.
  [arXiv:2406.12045](https://arxiv.org/abs/2406.12045)
- Zheng, L., et al. *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena.* NeurIPS 2023.
  [arXiv:2306.05685](https://arxiv.org/abs/2306.05685)
- Shannon, C. E. *A Mathematical Theory of Communication.* Bell System Technical Journal, 1948.

---

## 🙏 **Acknowledgements**

Thank you to **Sandra Wang**, our Challenge Advisor at Automation Anywhere, for the dataset, guidance, and
feedback on our metric definitions; to **Ananya Devarakonda**, our AI Studio Coach, for keeping us on track and for
the starter tooling; and to the **Break Through Tech AI** program for making this collaboration possible.
