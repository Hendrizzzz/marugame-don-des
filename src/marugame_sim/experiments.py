"""Run the complete evidence-generation pipeline."""

from __future__ import annotations

from datetime import datetime
import hashlib
import importlib.metadata as metadata
import platform
from pathlib import Path
import shutil
import sys

import pandas as pd

from .analysis import build_baseline_validation, build_sensitivity_summary, summarize_scenarios
from .config import (
    BASE_SEED,
    DATA_PATH,
    OUTPUT_FIGURES_DIR,
    OUTPUT_RUNS_DIR,
    OUTPUT_TABLES_DIR,
    PROJECT_ROOT,
    REPLICATIONS,
    RUN_MANIFEST_PATH,
    SCENARIOS,
)
from .data_loader import load_observed_data, observed_summary_frame
from .model import run_replication
from .plots import write_figures


def run_all(
    *,
    output_tables_dir: Path = OUTPUT_TABLES_DIR,
    output_figures_dir: Path = OUTPUT_FIGURES_DIR,
    output_runs_dir: Path = OUTPUT_RUNS_DIR,
    update_manifest: bool = True,
) -> dict[str, Path]:
    run_id = _build_run_id()
    run_dir = output_runs_dir / run_id
    run_tables_dir = run_dir / "tables"
    run_figures_dir = run_dir / "figures"

    for directory in [output_tables_dir, output_figures_dir, output_runs_dir, run_tables_dir, run_figures_dir]:
        directory.mkdir(parents=True, exist_ok=True)

    observed = load_observed_data(DATA_PATH)
    observed_summary = observed_summary_frame(observed)
    observed_summary_path = output_tables_dir / "observed_data_summary.csv"
    observed_summary.to_csv(observed_summary_path, index=False)

    rows = []
    for scenario in SCENARIOS:
        if not scenario.enabled:
            continue
        for replication in range(1, REPLICATIONS + 1):
            seed = BASE_SEED + replication
            rows.append(
                run_replication(
                    scenario,
                    observed,
                    replication=replication,
                    seed=seed,
                )
            )

    replication_results = pd.DataFrame(rows)
    replication_results_path = output_tables_dir / "replication_results.csv"
    replication_results.to_csv(replication_results_path, index=False)

    scenario_summary = summarize_scenarios(replication_results)
    scenario_summary_path = output_tables_dir / "scenario_summary.csv"
    scenario_summary.to_csv(scenario_summary_path, index=False)

    baseline_validation = build_baseline_validation(observed, replication_results)
    baseline_validation_path = output_tables_dir / "baseline_validation.csv"
    baseline_validation.to_csv(baseline_validation_path, index=False)

    sensitivity_summary = build_sensitivity_summary(scenario_summary)
    sensitivity_summary_path = output_tables_dir / "sensitivity_summary.csv"
    sensitivity_summary.to_csv(sensitivity_summary_path, index=False)

    figure_paths = write_figures(observed, scenario_summary, output_figures_dir)

    current_output_paths = [
        observed_summary_path,
        replication_results_path,
        scenario_summary_path,
        baseline_validation_path,
        sensitivity_summary_path,
        *figure_paths,
    ]
    run_scoped_paths = _copy_run_outputs(current_output_paths, run_tables_dir, run_figures_dir)
    source_hash = _source_tree_hash()
    run_log_path = _write_run_log(
        run_dir,
        run_id,
        source_hash,
        current_output_paths,
        run_scoped_paths,
    )
    if update_manifest:
        _append_run_manifest(run_id, source_hash, [*run_scoped_paths, run_log_path])

    return {
        "observed_summary": observed_summary_path,
        "replication_results": replication_results_path,
        "scenario_summary": scenario_summary_path,
        "baseline_validation": baseline_validation_path,
        "sensitivity_summary": sensitivity_summary_path,
        "run_log": run_log_path,
    }


def _build_run_id() -> str:
    return f"evidence_generation_{datetime.now().strftime('%Y%m%d_%H%M%S')}"


def _copy_run_outputs(paths: list[Path], tables_dir: Path, figures_dir: Path) -> list[Path]:
    copied = []
    for path in paths:
        destination_dir = figures_dir if path.suffix.lower() == ".png" else tables_dir
        destination = destination_dir / path.name
        shutil.copy2(path, destination)
        copied.append(destination)
    return copied


def _write_run_log(
    run_dir: Path,
    run_id: str,
    source_hash: str,
    current_paths: list[Path],
    run_scoped_paths: list[Path],
) -> Path:
    path = run_dir / "run_log.txt"
    lines = [
        "Marugame Udon SimPy evidence-generation run",
        f"run_id: {run_id}",
        f"timestamp: {datetime.now().isoformat(timespec='seconds')}",
        f"command: python -m marugame_sim.experiments",
        f"source_tree_sha256: {source_hash}",
        f"base_seed: {BASE_SEED}",
        f"replications_per_scenario: {REPLICATIONS}",
        f"input_data: {DATA_PATH}",
        "environment:",
        f"- python=={platform.python_version()}",
        *_package_version_lines(),
        "current_outputs:",
    ]
    lines.extend(f"- {p} | sha256={_file_hash(p)}" for p in current_paths)
    lines.append("run_scoped_outputs:")
    lines.extend(f"- {p} | sha256={_file_hash(p)}" for p in run_scoped_paths)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _display_path(path: Path) -> str:
    try:
        return path.resolve().relative_to(PROJECT_ROOT.resolve()).as_posix()
    except ValueError:
        return path.as_posix()


def _append_run_manifest(run_id: str, source_hash: str, paths: list[Path]) -> None:
    generated = "<br>".join(_display_path(p) for p in paths)
    timestamp = datetime.now().isoformat(timespec="seconds")
    data_path = DATA_PATH.relative_to(PROJECT_ROOT).as_posix()
    row = (
        f"| {run_id} "
        f"| {timestamp} "
        f"| `python -m marugame_sim.experiments` "
        f"| source sha256 `{source_hash[:16]}` "
        f"| `{data_path}` "
        f"| all configured scenarios "
        f"| common random streams, base {BASE_SEED}, {REPLICATIONS} reps/scenario "
        f"| {generated} "
        f"| Generated run-scoped outputs with output hashes in run log. |\n"
    )
    text = RUN_MANIFEST_PATH.read_text(encoding="utf-8")
    RUN_MANIFEST_PATH.write_text(text.rstrip() + "\n" + row, encoding="utf-8")


def _source_tree_hash() -> str:
    hasher = hashlib.sha256()
    patterns = [
        "src/**/*.py",
        "tests/**/*.py",
        "requirements*.txt",
        "README.md",
        "docs/*.md",
    ]
    paths: set[Path] = set()
    for pattern in patterns:
        paths.update(PROJECT_ROOT.glob(pattern))
    excluded_names = {
        "docs/CLAIMS_LEDGER.md",
        "docs/CURRENT_PAPER_AUDIT.md",
        "docs/PAPER_REVISION_NOTES.md",
        "docs/Project_Critical_Evaluation.md",
        "docs/RESEARCH_GAP.md",
    }
    excluded = {RUN_MANIFEST_PATH.resolve()}
    for path in sorted(p for p in paths if p.is_file() and p.resolve() not in excluded):
        relative = path.relative_to(PROJECT_ROOT).as_posix()
        if relative in excluded_names:
            continue
        hasher.update(relative.encode("utf-8"))
        hasher.update(b"\0")
        hasher.update(path.read_bytes())
        hasher.update(b"\0")
    return hasher.hexdigest()


def _file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _package_version_lines() -> list[str]:
    packages = ["simpy", "pandas", "numpy", "matplotlib", "seaborn", "scipy", "pytest"]
    lines = []
    for package in packages:
        try:
            version = metadata.version(package)
        except metadata.PackageNotFoundError:
            version = "not-installed"
        lines.append(f"- {package}=={version}")
    return lines


def main() -> int:
    outputs = run_all()
    for label, path in outputs.items():
        print(f"{label}: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
