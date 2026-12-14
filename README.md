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

- Built a **two-metric evaluation framework** for agent benchmarks. *Correctness* combines a deterministic Python audit
  (4 checks) with an LLM-as-a-judge rubric (4 semantic dimensions). *Tool usage diversity* is the normalized Shannon
  entropy of reference tool calls.
- **Validated the metrics with controlled corruptions.** We injected 7 kinds of defects into τ²-bench and 4 into the
  synthetic data at rates of 0–100%. The evaluator's score matched the pre-declared expected score at every rate
  (**10 of 10 domain runs PASS**), and every corrupted task was flagged in the intended check.
- **Scored 342 benchmark tasks** without running any agent: Automation Anywhere's 64 synthetic tasks in 7 enterprise
  domains and 278 τ²-bench tasks in 3 domains.
- **Found concrete defects in the synthetic dataset.** The LLM judge rated 62% of synthetic rubric judgments
  *uncertain* and 11.5% *violations*, for a mean semantic correctness of **57.5%**. The stricter deterministic audit
  scored **84.1%**, against **98.2%** for τ²-bench. Examples include mock tools that return the same transaction for
  every input, missing policy-required steps, and reference calls that break tool contracts.
- Made every result **reproducible**: one locked environment, seeded experiments, SHA-256 fingerprints of all inputs,
  and a single script that regenerates every figure below.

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
- **τ²-bench has an executable ground truth.** Real tools and a database let us replay every reference call and check
  the final state, which is much stronger evidence than static reading.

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
For τ²-bench, every reference action is executed in order on a fresh copy of the database. Replay stops at the first
invalid call, and the final state is compared with the benchmark's assertions.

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
Diversity is validated by subsetting the data to a single tool, which should drop the score to 0, and to single-tool
tasks only, which should lower it.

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

| Dataset | Tasks | Deterministic correctness | Tasks passing all checks | LLM-judge correctness | Tool usage diversity | Metric validation |
|---|---:|---:|---:|---:|---:|---|
| Synthetic (7 domains) | 64 | 94.5%, or **84.1%** with the stricter audit | 78.1% | **57.5%** (63 tasks) | 0.86–0.90 | 7 / 7 PASS |
| τ²-bench (3 domains) | 278 | **98.2%** | 94.6% | 50.0% vs. 21.4% synthetic¹ | 0.52–0.81 | 3 / 3 PASS |

¹ Pilot with the newer judge prompt, one sampled task per domain (3 τ² and 7 synthetic tasks). It shows the
direction of the gap, but the sample is too small to report a τ²-bench average.

### 1. The correctness metric works: injected defects are caught exactly

![Expected vs observed scores under corruption](docs/images/corruption_validation.png)

*Figure 2. Each line is one of the 7 corruption types injected into τ²-bench at 0–100% of eligible tasks. The gray
line is the score the harness predicted before running; the orange dots are what the evaluator produced. They agree
at every point, every corrupted task was caught in the intended check, and the same holds for all 7 synthetic
domains (4 corruption types each). Running the experiment twice gives byte-identical reports.*

### 2. τ²-bench is more correct than the synthetic dataset

![Deterministic correctness by domain](docs/images/deterministic_correctness.png)

*Figure 3. The solid bars are the average check score; the hatched bars are the share of tasks with no failed check.
τ²-bench airline and telecom pass every check under real tool replay. Retail loses points on 15 tasks: 5 reference
products or orders that don't exist in the database, 8 fail with "User not found", and 2 break a tool precondition
(exchanging an undelivered order, or an insufficient gift-card balance). Synthetic healthcare prior authorization
(33% of tasks clean) and banking customer onboarding (50%) have the most signature defects: reference calls pass
objects that don't match the declared types (for example, `clinical_data` that isn't a `ClinicalDocumentationResult`)
or a `customer_id` that isn't a string. The bars use the static synthetic reader so that
both datasets go through the same harness. The stricter standalone audit, which also simulates mock-tool outputs,
lowers the synthetic score to **84.1%**: banking fraud monitoring falls to 75% because every expected output
contradicts the mock tool.*

### 3. The LLM judge finds semantic problems that rules cannot

![LLM judge results on the synthetic dataset](docs/images/llm_judge_synthetic.png)

*Figure 4. Mean semantic correctness ranges from 47.5% (insurance claims) to 80.4% (banking deposits). Across 252
judgments, 62% are "uncertain", meaning the task does not contain enough evidence to confirm it, and 29 are outright
violations. Most violations are in policy compliance: reference workflows skip steps the policy requires, such as
checking fraud databases before scoring or routing a claim to an adjuster. One healthcare reference call sets
`insurance=null` even though the tool requires an insurance object.*

### 4. Tool usage diversity behaves correctly but does not reflect quality on its own

![Tool usage diversity](docs/images/tool_usage_diversity.png)

*Figure 5. Restricting the data to a single tool drops every domain to 0.00, and keeping only single-tool tasks
lowers each τ²-bench score, so the metric passes its validation tests. However, the synthetic data scores **higher**
(0.86–0.90) than τ²-bench (0.52–0.81). Each synthetic reference solution scripts nearly every tool in a small
inventory, whereas τ²-bench tasks are targeted: most telecom tasks need just one call. Entropy rewards even spread,
not realistic task variety.*

### Against the challenge's success criteria

| Criterion | Result |
|---|---|
| Discriminative power | ✅ Correctness separates the datasets (98.2% vs. 84.1% deterministic; the LLM pilot gives 50% vs. 21%). ⚠️ Diversity separates them too, but in the opposite direction. |
| Score-to-reality alignment | ✅ For correctness: every low score traces to a concrete, cited defect. |
| Metric validation | ✅ 10 / 10 deterministic validation runs pass; the diversity perturbations pass. |
| Actionable reporting | ✅ Per-task `report.md` files list the failing task, check, and evidence. |
| Reproducibility | ✅ Seeded runs give byte-identical reports; inputs are hashed and the environment is locked. |

---

## 💬 **Discussion and Reflection**

**What worked.**
- *Declaring expected results before corrupting.* Each mutation declares the exact check vector it should produce,
  not just "the score should go down". A defect caught by the wrong check, or an average that happens to match,
  therefore still fails validation. All 3,800 corrupted evaluations matched their declared vectors.
- *Executing τ²-bench rather than reading it.* Real tool replay turned "looks plausible" into "provably runs," and
  surfaced 15 retail tasks with missing entities or failing preconditions.
- *Separating the two correctness scorers.* The deterministic audit and the LLM judge disagree in useful ways.
  Banking fraud monitoring passes every static check, yet the judge flagged 13 issues in it; the two catch different
  kinds of error.

**What didn't work, and why.**
- *Comparing synthetic and τ²-bench evidence.* Synthetic tasks have mock tools and no database, so they can only be
  checked statically. We keep their scores separate and label them, but the 98.2% vs. 94.5% comparison is not
  strictly like for like.
- *The LLM judge is cautious and costly.* 62% "uncertain" judgments partly reflect missing context in the synthetic
  tasks, which is a finding in itself, but they also make the score harder to interpret. Only a small τ²-bench
  sample with the final prompt is saved in this repository, so the cross-dataset LLM comparison is a pilot. On the constructed
  controls, the judge had no false positives on clean tasks (0%), but it sometimes penalized dimensions beyond the
  one we corrupted, so its control validation did not fully pass.
- *Diversity as a quality signal.* Normalized entropy measures spread, not coverage of realistic scenarios. Long,
  scripted synthetic workflows inflate it, so it should not be read as "higher is better" across datasets.

---

## 🚀 **Next Steps**

- **Run the LLM judge on all of τ²-bench**, and use several judge models or repeated runs (an "LLM jury") to measure
  agreement and reduce the uncertain rate.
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
