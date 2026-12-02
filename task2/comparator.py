"""Compare the element mappings in two Task 1 YAML files."""

import argparse
import json
import re
from pathlib import Path

# Task 1 emits block YAML with JSON-quoted names and requirement IDs.
QUOTED = r'"(?:[^"\\\n]|\\.)*"'
ELEMENT = re.compile(
    rf"^element(?P<number>[1-9]\d*):\n"
    rf"  name: (?P<name>{QUOTED})\n"
    rf"  requirements:\n"
    rf"(?P<requirements>(?:    - {QUOTED}(?:\n|$))+)",
    re.MULTILINE,
)
NO_ELEMENT_DIFFERENCES = "NO DIFFERENCES IN REGARDS TO ELEMENT NAMES"
NO_REQUIREMENT_DIFFERENCES = "NO DIFFERENCES IN REGARDS TO ELEMENT REQUIREMENTS"


def _read_task1_yaml(path):
    path = Path(path)
    content = path.read_text(encoding="utf-8-sig")
    if content.strip() == "{}":
        return {}

    elements = {}
    element_numbers = set()
    cursor = 0
    for match in ELEMENT.finditer(content):
        if content[cursor:match.start()].strip():
            raise ValueError(f"{path}: unexpected content before element{match['number']}.")
        cursor = match.end()
        name = json.loads(match["name"])
        requirements = {json.loads(line[6:]) for line in match["requirements"].splitlines()}
        if not name.strip() or any(not requirement.strip() for requirement in requirements):
            raise ValueError(f"{path}: element names and requirements must be nonempty.")
        if match["number"] in element_numbers or name in elements:
            raise ValueError(f"{path}: duplicate element number or name.")
        element_numbers.add(match["number"])
        elements[name] = requirements

    if not elements or content[cursor:].strip():
        raise ValueError(f"{path}: expected the YAML schema emitted by Task 1.")
    return elements


def load_inputs(first, second):
    """Read two Task 1 YAML files into element-name to requirement-ID mappings."""
    return _read_task1_yaml(first), _read_task1_yaml(second)


def compare_element_names(first, second, destination):
    """Write one line per name found in exactly one input."""
    differences = sorted(first.keys() ^ second.keys())
    Path(destination).write_text(
        "\n".join(differences or [NO_ELEMENT_DIFFERENCES]) + "\n", encoding="utf-8"
    )
    return differences


def compare_element_requirements(first, second, destination):
    """Write one (name, requirement ID) tuple per changed association."""
    first_pairs = {(name, requirement) for name, requirements in first.items()
                   for requirement in requirements}
    second_pairs = {(name, requirement) for name, requirements in second.items()
                    for requirement in requirements}
    differences = sorted(first_pairs ^ second_pairs)
    Path(destination).write_text(
        "\n".join([repr(pair) for pair in differences] or [NO_REQUIREMENT_DIFFERENCES]) + "\n",
        encoding="utf-8",
    )
    return differences


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("task2-output"))
    args = parser.parse_args()

    try:
        first, second = load_inputs(args.first, args.second)
        args.output_dir.mkdir(parents=True, exist_ok=True)
        names = compare_element_names(first, second, args.output_dir / "element-name-differences.txt")
        pairs = compare_element_requirements(first, second, args.output_dir / "element-requirement-differences.txt")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
    print(f"Wrote {len(names)} name differences and {len(pairs)} requirement pairs to {args.output_dir}")

