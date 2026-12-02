"""Run the COMP-5700 extractor, comparator, and Hadolint executor."""

import argparse
import subprocess
from pathlib import Path

from task1 import extractor
from task2 import comparator
from task3 import executor


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first_pdf", type=Path)
    parser.add_argument("second_pdf", type=Path)
    parser.add_argument("dockerfiles", type=Path, help="Dockerfiles ZIP or directory")
    parser.add_argument("--hadolint", default="hadolint", help="Hadolint executable or path")
    parser.add_argument("--output-dir", type=Path, default=Path("project-output"))
    args = parser.parse_args()

    extracted = args.output_dir / "task1"
    compared = args.output_dir / "task2"
    scanned = args.output_dir / "task3"
    try:
        if not args.dockerfiles.exists():
            raise ValueError(f"Dockerfiles input does not exist: {args.dockerfiles}")
        documents = extractor.validate_inputs(args.first_pdf, args.second_pdf)
        _, records = extractor.extract_kdes(documents, extracted)
        extractor.dump_outputs(records, extracted / "outputs.txt")

        first, second = comparator.load_inputs(
            extracted / f"{args.first_pdf.stem}-kdes.yaml",
            extracted / f"{args.second_pdf.stem}-kdes.yaml",
        )
        compared.mkdir(parents=True, exist_ok=True)
        names = compared / "element-name-differences.txt"
        requirements = compared / "element-requirement-differences.txt"
        comparator.compare_element_names(first, second, names)
        comparator.compare_element_requirements(first, second, requirements)

        scanned.mkdir(parents=True, exist_ok=True)
        rule_report = scanned / "hadolint-rules.txt"
        print(", ".join(executor.map_rules(*executor.load_differences(names, requirements), rule_report)),
              flush=True)
        findings = executor.run_hadolint(rule_report, args.dockerfiles, args.hadolint)
        csv_path = scanned / "hadolint-results.csv"
        summary = executor.write_scan_csv(findings, csv_path)
        print(f"Wrote {len(summary)} rows to {csv_path}")
    except (OSError, ValueError, RuntimeError, executor.BadZipFile, subprocess.TimeoutExpired) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()

