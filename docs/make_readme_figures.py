"""Regenerate the figures and summary tables used in the project README.

Run from the repository root after installing the optional extras:

    uv sync --locked --extra tau2 --extra notebook
    uv run --no-sync python docs/make_readme_figures.py --tau2-root /path/to/tau2-bench

The script runs the deterministic correctness evaluator (with corruption
validation) on all seven synthetic domains and the three τ²-bench base splits,
computes tool usage diversity from the reference tool calls, reads the saved
LLM-judge results in llm_synthetic_results/, and writes PNG figures to
docs/images/ plus a JSON summary to docs/images/summary.json. No LLM calls are
made. Pass --reuse to plot existing reports in output/readme-figures/.
"""

from __future__ import annotations

import argparse
import csv
import json
import subprocess
import sys
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from correctness_op.deterministic_audit import SYSTEM  # noqa: E402
from evaluation.tool_usage_diversity import calculate_diversity, validate_perturbations  # noqa: E402

OUT = ROOT / "output" / "readme-figures"
IMAGES = ROOT / "docs" / "images"
SEED, RATES = 42, ("0", ".1", ".25", ".5", "1")
TAU_DOMAINS = ("retail", "airline", "telecom")
SYNTHETIC = sorted(p.parent for p in (ROOT / "data").glob("*/test_cases.json"))
LLM_DIRS = {
    "banking_accounts_deposits": "llm_banking_account_deposits_results",
    "banking_customer_onboarding": "llm_banking_customer_results",
    "banking_fraud_monitoring": "llm_banking_fraud_mon_results",
    "healthcare_patient_onboarding": "llm_healthcare_patient_results",
    "healthcare_prior_authorization": "llm_healthcare_prior_auth_results",
    "insurance_claims_intake": "llm_insurance_claims_results",
    "manufacturing_purchase_to_pay": "llm_manufacturing_results",
}
DIMENSIONS = ("task_consistency", "expected_outcome_validity", "policy_compliance", "workflow_feasibility")

# Validated reference palette (dataviz skill): slot 1 blue, slot 2 orange; blue/gray/red diverging.
SYN, TAU = "#257de0", "#f47230"
GOOD, MID, BAD = "#257de0", "#c4c4c4", "#ec4647"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2, "axes.titlesize": 12,
    "axes.titleweight": "bold", "axes.titlecolor": INK, "xtick.color": INK2, "ytick.color": INK2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "axes.axisbelow": True,
    "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
    "figure.dpi": 150, "savefig.bbox": "tight", "savefig.facecolor": "white",
})


def label(name: str) -> str:
    return name.replace("_", " ")


def run(name: str, module: str, args: list, reuse: bool) -> tuple[dict, dict]:
    directory = OUT / name
    if not (reuse and (directory / "report.json").is_file()):
        command = [sys.executable, "-m", module, *map(str, args), "--validate-corruptions",
                   "--seed", str(SEED), "--rates", *RATES, "--output", str(directory)]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
        if result.returncode not in (0, 1, 3):
            raise RuntimeError(f"{name} exited {result.returncode}\n{result.stderr[-2000:]}")
        print(f"{name}: exit {result.returncode}", flush=True)
    return (json.loads((directory / "report.json").read_text()),
            json.loads((directory / "manifest.json").read_text()))


def synthetic_calls(manifest: dict) -> tuple[list[str], list[list[str]]]:
    entries = manifest["tasks"]
    inventory = sorted(entries[0]["task"]["tools"].keys() | SYSTEM.keys())
    calls = []
    for entry in entries:
        fixture = entry["task"].get("python_fixture") or {}
        actions = fixture.get("attributes", {}).get("expected_tool_calls") or []
        calls.append([c["name"] for c in actions if isinstance(c, dict) and isinstance(c.get("name"), str)])
    return inventory, calls


def tau_calls(manifest: dict) -> tuple[list[str], list[list[str]]]:
    from evaluation.tau2.runtime import context

    entries = manifest["tasks"]
    _, validators, _ = context(json.dumps(entries[0]["task"]["source"], sort_keys=True))
    inventory = sorted(validators["assistant"])
    calls = []
    for entry in entries:
        actions = (entry["task"]["definition"].get("evaluation_criteria") or {}).get("actions") or []
        calls.append([c["name"] for c in actions if isinstance(c, dict) and isinstance(c.get("name"), str)
                      and (c.get("requestor") or "assistant") == "assistant"])
    return inventory, calls


def diversity(inventory: list[str], calls: list[list[str]]) -> dict:
    metrics = calculate_diversity(dict(Counter(c for task in calls for c in task)), inventory)
    report = {**metrics, "task_calls": [{"task_id": i, "calls": c} for i, c in enumerate(calls)]}
    perturbed = validate_perturbations(report, inventory)
    return {
        "inventory": len(inventory),
        "used": metrics["distinct_tools_used"],
        "calls": metrics["recognized_tool_calls"],
        "baseline": metrics["normalized_tool_usage_diversity"],
        "one_global_tool": perturbed["strict_single_tool"]["normalized_tool_usage_diversity"],
        "one_tool_tasks": perturbed["task_level_single_tool_subset"]["normalized_tool_usage_diversity"],
    }


def llm_scores() -> dict:
    rows = {}
    for domain, folder in LLM_DIRS.items():
        with open(ROOT / "llm_synthetic_results" / folder / "task_scores.csv") as handle:
            tasks = list(csv.DictReader(handle))
        counts = {d: Counter(float(t[d]) for t in tasks) for d in DIMENSIONS}
        rows[domain] = {
            "judged": len(tasks),
            "mean": sum(float(t["task_score"]) for t in tasks) / len(tasks),
            "dimension_counts": {d: {str(k): v for k, v in c.items()} for d, c in counts.items()},
        }
    return rows


def save(fig, name: str) -> None:
    IMAGES.mkdir(parents=True, exist_ok=True)
    fig.savefig(IMAGES / name)
    plt.close(fig)
    print(f"wrote docs/images/{name}")


def legend_patches(items):
    from matplotlib.patches import Patch
    return [Patch(facecolor=c, label=t) for t, c in items]


def fig_dataset_overview(rows: list[dict]) -> None:
    fig, (left, right) = plt.subplots(1, 2, figsize=(12, 4.8), layout="constrained")
    names = [r["label"] for r in rows][::-1]
    colors = [SYN if r["family"] == "synthetic" else TAU for r in rows][::-1]
    tasks = [r["tasks"] for r in rows][::-1]
    positions = list(range(len(rows)))
    left.barh(positions, tasks, color=colors, height=0.65)
    for y, value in enumerate(tasks):
        left.text(value + 1.5, y, str(value), va="center", color=INK, fontsize=9)
    left.set(title="Tasks per domain", xlabel="Tasks", xlim=(0, max(tasks) * 1.12))
    left.set_yticks(positions, names)
    left.grid(axis="y", visible=False)
    data = [r["calls_per_task"] for r in rows][::-1]
    parts = right.boxplot(data, positions=positions, orientation="horizontal", widths=0.55,
                          patch_artist=True, showfliers=True,
                          medianprops={"color": INK, "linewidth": 1.5},
                          flierprops={"marker": "o", "markersize": 3, "markeredgecolor": INK2})
    for patch, color in zip(parts["boxes"], colors):
        patch.set(facecolor=color, edgecolor=color, alpha=0.85)
    right.set(title="Reference tool calls per task", xlabel="Tool calls in the reference solution")
    right.set_yticks(positions, [""] * len(positions))
    right.grid(axis="y", visible=False)
    fig.legend(handles=legend_patches([("Synthetic (Automation Anywhere)", SYN), ("τ²-bench (base split)", TAU)]),
               loc="lower center", ncols=2, bbox_to_anchor=(0.5, -0.07))
    save(fig, "dataset_overview.png")


def fig_correctness(rows: list[dict]) -> None:
    fig, ax = plt.subplots(figsize=(11, 5), layout="constrained")
    names = [r["label"] for r in rows]
    x = range(len(rows))
    width = 0.38
    det = [r["deterministic"] * 100 for r in rows]
    passed = [r["task_pass_rate"] * 100 for r in rows]
    colors = [SYN if r["family"] == "synthetic" else TAU for r in rows]
    ax.bar([i - width / 2 for i in x], det, width, color=colors, label="Average check score")
    ax.bar([i + width / 2 for i in x], passed, width, color="white", edgecolor=colors, linewidth=1.5,
           hatch="////", label="Tasks passing every check")
    for i, (a, b) in enumerate(zip(det, passed)):
        ax.text(i - width / 2, a + 1, f"{a:.0f}", ha="center", fontsize=8, color=INK)
        ax.text(i + width / 2, b + 1, f"{b:.0f}", ha="center", fontsize=8, color=INK)
    ax.set_xticks(list(x), names, rotation=30, ha="right")
    ax.set(ylim=(0, 110), ylabel="Percent", title="Deterministic correctness by domain")
    ax.grid(axis="x", visible=False)
    from matplotlib.patches import Patch
    handles = [*legend_patches([("Synthetic", SYN), ("τ²-bench", TAU)]),
               Patch(facecolor=INK2, label="Average check score (solid)"),
               Patch(facecolor="white", edgecolor=INK2, hatch="////", label="Tasks passing every check (hatched)")]
    fig.legend(handles=handles, loc="lower center", ncols=4, bbox_to_anchor=(0.5, -0.08))
    save(fig, "deterministic_correctness.png")


def fig_llm(llm: dict) -> None:
    fig, (left, right) = plt.subplots(1, 2, figsize=(13, 4.8), layout="constrained",
                                      gridspec_kw={"width_ratios": [1, 1.25]})
    order = sorted(llm, key=lambda d: llm[d]["mean"])
    means = [llm[d]["mean"] * 100 for d in order]
    left.barh([label(d) for d in order], means, color=SYN, height=0.6)
    for y, value in enumerate(means):
        left.text(value + 1, y, f"{value:.1f}%", va="center", fontsize=9, color=INK)
    left.axvline(100, color=INK2, linewidth=1, linestyle=":")
    left.set(xlim=(0, 110), xlabel="Mean semantic correctness (L)", title="LLM judge score by synthetic domain")
    left.grid(axis="y", visible=False)

    totals = {d: Counter() for d in DIMENSIONS}
    for domain in llm.values():
        for dim, counts in domain["dimension_counts"].items():
            totals[dim].update({float(k): v for k, v in counts.items()})
    names = [label(d) for d in DIMENSIONS][::-1]
    start = [0] * len(DIMENSIONS)
    for score, color, text in ((1.0, GOOD, "Supported (1)"), (0.5, MID, "Uncertain (0.5)"), (0.0, BAD, "Violation (0)")):
        values = [totals[d][score] for d in DIMENSIONS][::-1]
        right.barh(names, values, left=start, color=color, edgecolor="white", linewidth=2, height=0.6, label=text)
        for y, (s, v) in enumerate(zip(start, values)):
            if v >= 4:
                right.text(s + v / 2, y, str(v), ha="center", va="center", fontsize=9,
                           color="white" if color != MID else INK)
        start = [s + v for s, v in zip(start, values)]
    right.set(xlabel="Tasks (all seven synthetic domains)", title="Judgments per rubric dimension")
    right.grid(axis="y", visible=False)
    right.legend(loc="lower center", ncols=3, bbox_to_anchor=(0.5, -0.3))
    save(fig, "llm_judge_synthetic.png")


def fig_validation(reports: dict) -> None:
    names = [n for n in ("τ² retail", "τ² airline", "τ² telecom") if n in reports]
    kinds = sorted({c["kind"] for n in names for c in reports[n]["campaigns"]})
    fig, axes = plt.subplots(1, len(names), figsize=(4.2 * len(names), 4.2), layout="constrained", sharey=True)
    for ax, name in zip(axes, names):
        rows = reports[name]["campaigns"]
        for kind in kinds:
            pts = sorted((c["requested_rate"], c["expected_score"], c["observed_score"]) for c in rows if c["kind"] == kind)
            if not pts:
                continue
            ax.plot([p[0] * 100 for p in pts], [p[1] * 100 for p in pts], color=MID, linewidth=2, zorder=1)
            ax.scatter([p[0] * 100 for p in pts], [p[2] * 100 for p in pts], s=22, color=TAU,
                       edgecolor="white", linewidth=1, zorder=2)
        status = reports[name]["status"].upper()
        ax.set(title=f"{name} · validation {status}", xlabel="Requested corruption rate (%)")
    axes[0].set_ylabel("Dataset correctness score (%)")
    from matplotlib.lines import Line2D
    fig.legend(handles=[Line2D([], [], color=MID, linewidth=2, label="Expected score (declared before running)"),
                        Line2D([], [], color=TAU, marker="o", linestyle="", markeredgecolor="white",
                               label="Observed score from the evaluator")],
               loc="lower center", ncols=2, bbox_to_anchor=(0.5, -0.1))
    fig.suptitle(f"Corruption validation: {len(kinds)} defect types injected at 0–100% of eligible tasks",
                 fontweight="bold", color=INK)
    save(fig, "corruption_validation.png")


def fig_diversity(rows: list[dict]) -> None:
    fig, ax = plt.subplots(figsize=(11, 5), layout="constrained")
    names = [r["label"] for r in rows]
    x = list(range(len(rows)))
    width = 0.38
    colors = [SYN if r["family"] == "synthetic" else TAU for r in rows]
    full = [r["diversity"]["baseline"] for r in rows]
    subset = [r["diversity"]["one_tool_tasks"] for r in rows]
    ax.bar([i - width / 2 for i in x], full, width, color=colors)
    ax.bar([i + width / 2 for i in x], [v or 0 for v in subset], width, color="white", edgecolor=colors,
           linewidth=1.5, hatch="////")
    for i, (a, b) in enumerate(zip(full, subset)):
        ax.text(i - width / 2, a + 0.02, f"{a:.2f}", ha="center", fontsize=8, color=INK)
        ax.text(i + width / 2, (b or 0) + 0.02, f"{b:.2f}" if b is not None else "n/a", ha="center",
                fontsize=8, color=INK if b is not None else INK2)
    ax.set_xticks(x, names, rotation=30, ha="right")
    ax.set(ylim=(0, 1.08), ylabel="Normalized entropy  H / ln(K)")
    ax.set_title("Tool usage diversity, with the perturbation checks\n"
                 "Keeping calls to only one tool drops every domain to 0.00; "
                 "n/a = no single-tool tasks to subset", loc="center")
    ax.grid(axis="x", visible=False)
    from matplotlib.patches import Patch
    handles = [*legend_patches([("Synthetic", SYN), ("τ²-bench", TAU)]),
               Patch(facecolor=INK2, label="All tasks (solid)"),
               Patch(facecolor="white", edgecolor=INK2, hatch="////", label="Only single-tool tasks (hatched)")]
    fig.legend(handles=handles, loc="lower center", ncols=4, bbox_to_anchor=(0.5, -0.08))
    save(fig, "tool_usage_diversity.png")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--tau2-root", type=Path, required=True, help="τ²-bench checkout at the pinned commit")
    parser.add_argument("--reuse", action="store_true", help="reuse reports already in output/readme-figures")
    args = parser.parse_args()

    reports, rows = {}, []
    for dataset in SYNTHETIC:
        report, manifest = run(f"synthetic/{dataset.name}", "evaluation.synthetic",
                               ["--dataset", dataset], args.reuse)
        inventory, calls = synthetic_calls(manifest)
        reports[dataset.name] = report
        rows.append({"family": "synthetic", "name": dataset.name, "label": label(dataset.name), "report": report,
                     "calls": calls, "diversity": diversity(inventory, calls)})
    for domain in TAU_DOMAINS:
        report, manifest = run(f"tau2/{domain}", "evaluation.tau2",
                               ["--benchmark-root", args.tau2_root.resolve(), "--domain", domain], args.reuse)
        inventory, calls = tau_calls(manifest)
        reports[f"τ² {domain}"] = report
        rows.append({"family": "tau2", "name": domain, "label": f"τ² {domain}", "report": report,
                     "calls": calls, "diversity": diversity(inventory, calls)})

    for row in rows:
        report = row.pop("report")
        calls = row.pop("calls")
        row.update(tasks=report["task_count"], deterministic=report["baseline_score"],
                   task_pass_rate=report["baseline_summary"]["task_pass_rate"],
                   validation=report["status"], calls_per_task=[len(c) for c in calls],
                   check_failures={k: v["failed"] for k, v in report["baseline_summary"]["checks"].items()},
                   campaigns=sorted({c["kind"] for c in report["campaigns"]}))
    llm = llm_scores()

    fig_dataset_overview(rows)
    fig_correctness(rows)
    fig_llm(llm)
    fig_validation(reports)
    fig_diversity(rows)
    summary = {"datasets": rows, "llm_judge_synthetic": llm}
    (IMAGES / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False))
    print("wrote docs/images/summary.json")


if __name__ == "__main__":
    main()
