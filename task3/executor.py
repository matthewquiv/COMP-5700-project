"""Task 3: map CIS differences to Hadolint rules and summarize a Dockerfile scan."""

import argparse
import ast
import json
import os
import re
import subprocess
from pathlib import Path, PurePosixPath
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

import pandas as pd

NO_NAME_CHANGES = "NO DIFFERENCES IN REGARDS TO ELEMENT NAMES"
NO_REQUIREMENT_CHANGES = "NO DIFFERENCES IN REGARDS TO ELEMENT REQUIREMENTS"
NO_DIFFERENCES = "NO DIFFERENCES FOUND"
NO_MAPPING = "NO MAPPING FOUND"
COLUMNS = ["FilePath", "DefaultSeverity", "RULEID", "COUNT"]

# Docker CIS recommendations with a directly related Dockerfile lint rule.
CIS_RULES = {
    "4.1": ("DL3002",),
    "4.3": ("DL3015",),
    "4.6": ("DL3057",),
    "4.9": ("DL3020",),
    "4.10": ("DL3064",),
}
ELEMENT_RULES = {"healthcheck": ("DL3057",), "healthcheck instruction": ("DL3057",)}
# Suppress all other Hadolint rule IDs in the documented DL families in selected mode.
DOCKERFILE_RULE_IDS = {
    f"DL{number}" for start, end in ((1001, 1001), (3000, 3068), (4000, 4006))
    for number in range(start, end + 1)
}


def load_differences(names_path, requirements_path):
    """Read the two Task 2 reports and validate their format."""
    names = set(Path(names_path).read_text(encoding="utf-8-sig").splitlines()) - {""}
    requirements = set(Path(requirements_path).read_text(encoding="utf-8-sig").splitlines()) - {""}
    names = {name.strip() for name in names if name.strip()}
    requirements = {line.strip() for line in requirements if line.strip()}
    if not names or not requirements:
        raise ValueError("Each Task 2 report must contain entries or its no-differences message.")
    pairs = set()
    if requirements != {NO_REQUIREMENT_CHANGES}:
        for line in requirements:
            try:
                pair = ast.literal_eval(line)
            except (SyntaxError, ValueError) as error:
                raise ValueError(f"Invalid requirement tuple: {line}") from error
            if (not isinstance(pair, tuple) or len(pair) != 2
                    or not all(isinstance(value, str) and value.strip() for value in pair)
                    or not re.fullmatch(r"\d+(?:\.\d+)+", pair[1])):
                raise ValueError(f"Invalid requirement tuple: {line}")
            pairs.add(pair)
    if NO_NAME_CHANGES in names and names != {NO_NAME_CHANGES}:
        raise ValueError("The no-differences message cannot appear alongside element names.")
    return names - {NO_NAME_CHANGES}, pairs


def map_rules(names, pairs, destination):
    """Write Hadolint rule IDs or the status message specified by Task 3."""
    changed_names_with_ids = {name for name, _ in pairs}
    rules = {rule for _, requirement in pairs for rule in CIS_RULES.get(requirement, ())}
    for name in names - changed_names_with_ids:
        rules.update(ELEMENT_RULES.get(name.casefold(), ()))
    lines = sorted(rules) if rules else [NO_MAPPING if names or pairs else NO_DIFFERENCES]
    Path(destination).write_text("\n".join(lines) + "\n", encoding="utf-8")
    return lines


def run_hadolint(rule_report, dataset, executable="hadolint"):
    """Scan Dockerfiles from a ZIP or directory and return individual findings."""
    lines = set(Path(rule_report).read_text(encoding="utf-8").splitlines())
    if lines in ({NO_DIFFERENCES}, {NO_MAPPING}):
        selected = set()
    elif lines and lines <= {rule for rules in CIS_RULES.values() for rule in rules}:
        selected = lines
    else:
        raise ValueError("Invalid Hadolint rule report.")

    dataset = Path(dataset)
    findings = []
    count = 0
    # An explicit empty config keeps local severity overrides out of the report.
    env = {key: value for key, value in os.environ.items() if not key.upper().startswith("HADOLINT_")}
    with TemporaryDirectory() as temporary:
        config = Path(temporary, "hadolint.yaml")
        config.write_text("{}\n", encoding="utf-8")
        command = [str(executable), "--config", str(config), "--format", "json",
                   "--no-fail", "--disable-ignore-pragma"]
        if selected:
            for rule in sorted(DOCKERFILE_RULE_IDS - selected):
                command.extend(("--ignore", rule))
        for path, contents in _dockerfiles(dataset):
            count += 1
            run = subprocess.run([*command, "-"], input=contents, capture_output=True,
                                 check=False, timeout=120, env=env)
            if run.returncode:
                raise RuntimeError(f"Hadolint failed for {path}: {run.stderr.decode(errors='replace').strip()}")
            diagnostics = json.loads(run.stdout)
            if not isinstance(diagnostics, list):
                raise ValueError(f"Unexpected Hadolint JSON for {path}")
            for item in diagnostics:
                if item["code"] == "DL1000":
                    raise ValueError(f"Hadolint could not parse {path}: {item.get('message', '')}")
                if not selected or item["code"] in selected:
                    findings.append((path, item["level"], item["code"]))

    if not count:
        raise ValueError(f"No Dockerfiles found in {dataset}")
    return pd.DataFrame(findings, columns=COLUMNS[:3])


def _dockerfiles(dataset):
    def is_dockerfile(name):
        name = name.casefold()
        return not name.endswith(".dockerignore") and (
            name == "dockerfile" or name.startswith("dockerfile.") or name.endswith(".dockerfile")
        )

    if dataset.is_dir():
        for path in sorted(dataset.rglob("*")):
            if path.is_file() and is_dockerfile(path.name):
                yield path.relative_to(dataset).as_posix(), path.read_bytes()
    else:
        # Read ZIP entries in place and pass the contents through stdin.
        with ZipFile(dataset) as archive:
            for item in sorted(archive.infolist(), key=lambda entry: entry.filename):
                if not item.is_dir() and is_dockerfile(PurePosixPath(item.filename).name):
                    yield item.filename, archive.read(item)


def write_scan_csv(findings, destination):
    """Count repeated findings by file, severity, and rule."""
    summary = findings.groupby(COLUMNS[:3], sort=True).size().reset_index(name="COUNT")
    summary.to_csv(destination, columns=COLUMNS, index=False)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("names", type=Path, help="Task 2 element name report")
    parser.add_argument("requirements", type=Path, help="Task 2 requirement pair report")
    parser.add_argument("dataset", type=Path, nargs="?", help="Course ZIP or Dockerfile directory")
    parser.add_argument("--hadolint", default="hadolint", help="Hadolint executable")
    parser.add_argument("--output-dir", type=Path, default=Path("task3-output"))
    args = parser.parse_args()
    try:
        changes = load_differences(args.names, args.requirements)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        rule_report = args.output_dir / "hadolint-rules.txt"
        print(", ".join(map_rules(*changes, rule_report)))
        if args.dataset is not None:
            findings = run_hadolint(rule_report, args.dataset, args.hadolint)
            csv_path = args.output_dir / "hadolint-results.csv"
            summary = write_scan_csv(findings, csv_path)
            print(f"Wrote {len(summary)} rows to {csv_path}")
    except (OSError, ValueError, RuntimeError, BadZipFile, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


