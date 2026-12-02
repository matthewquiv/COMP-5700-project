"""Task 1: extract Docker CIS key data elements with Gemma 3."""

import argparse
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

MODEL = "google/gemma-3-1b-it"
PROMPTS = ("zero-shot", "few-shot", "chain-of-thought")
RECOMMENDATION = re.compile(
    r"(?m)^[ \t]*(\d+(?:\.\d+)+)[ \t]+"
    r"([^\n]+?(?:\n[^\n]+?){0,2}?)\s*\((?:Automated|Manual)\)[ \t]*"
    r"\n[ \t]*Profile Applicability:"
)


def validate_inputs(first, second):
    """Read and validate both PDF inputs before loading the model."""
    from pypdf import PdfReader
    from pypdf.errors import PdfReadError

    documents = []
    for path in map(Path, (first, second)):
        if path.suffix.lower() != ".pdf" or not path.is_file():
            raise ValueError(f"Expected a readable PDF file: {path}")
        try:
            with path.open("rb") as stream:
                if not stream.read(5) == b"%PDF-":
                    raise ValueError(f"Invalid PDF signature: {path}")
                stream.seek(0)
                reader = PdfReader(stream)
                if reader.is_encrypted:
                    raise ValueError(f"Encrypted PDF: {path}")
                pages = [page.extract_text() or "" for page in reader.pages]
        except (OSError, PdfReadError) as exc:
            raise ValueError(f"Cannot read {path}: {exc}") from exc
        if not any(page.strip() for page in pages):
            raise ValueError(f"No extractable text in {path}")
        documents.append((path, pages))
    first_path, second_path = (path.resolve() for path, _ in documents)
    if first_path != second_path and first_path.stem.casefold() == second_path.stem.casefold():
        raise ValueError("Different inputs must have distinct filenames for YAML output.")
    return documents


def _prompt(style, excerpt):
    source = Path(__file__).with_name("PROMPT.md").read_text(encoding="utf-8")
    template = source.split(f"# {style}\n\n```text\n", 1)[1].split("\n```", 1)[0]
    return template.replace("{{excerpt}}", excerpt)


def zero_shot_prompt(excerpt):
    return _prompt("zero-shot", excerpt)


def few_shot_prompt(excerpt):
    return _prompt("few-shot", excerpt)


def chain_of_thought_prompt(excerpt):
    return _prompt("chain-of-thought", excerpt)


def _generate_with_gemma():
    from transformers import pipeline

    generator = pipeline("text-generation", model=MODEL, device_map="auto", dtype="auto")

    def generate(prompt):
        messages = [{"role": "user", "content": prompt}]
        output = generator(messages, do_sample=False, max_new_tokens=768,
                           return_full_text=False, temperature=None, top_p=None, top_k=None)
        return output[0]["generated_text"]

    return generate


def _parse_output(raw, excerpt):
    candidate = raw.strip()
    fence = re.fullmatch(r"```(?:json)?\s*(.*?)\s*```", candidate, flags=re.DOTALL)
    elements = json.loads(fence[1] if fence else candidate)
    if not isinstance(elements, dict):
        raise ValueError("Expected a JSON object.")
    source_ids = {line.split(maxsplit=1)[0] for line in excerpt.splitlines()}
    validated = {}
    for requirement, name in elements.items():
        if requirement not in source_ids or not isinstance(name, str):
            continue
        name = " ".join(name.casefold().split()).strip("`")
        if name and any(letter.isalpha() for letter in name) and not re.fullmatch(
            r"(?:cis|req(?:uirement)?|element|control)[ #:_-]*[\d.]+", name
        ):
            validated[requirement] = name
    return validated


def extract_kdes(documents, output_dir, generate=None):
    """Run all three prompt styles and write one nested YAML mapping per PDF."""
    if generate is None:
        generate = _generate_with_gemma()
    builders = (zero_shot_prompt, few_shot_prompt, chain_of_thought_prompt)
    results = {}
    records = []
    for path, pages in documents:
        if path.stem in results:
            continue
        requirements_by_name = defaultdict(set)
        headings = [
            f"{match[1]} {' '.join(match[2].split())}"
            for page in pages
            for match in RECOMMENDATION.finditer(page)
        ]
        for start in range(0, len(headings), 8):
            batch = headings[start:start + 8]
            excerpt = "\n".join(batch)
            source = f"{path.name}, recommendations {start + 1}-{start + len(batch)}"
            print(source, flush=True)
            votes = defaultdict(Counter)
            for style, build_prompt in zip(PROMPTS, builders):
                prompt = build_prompt(excerpt)
                raw = generate(prompt)
                records.append((source, style, prompt, raw))
                try:
                    parsed = _parse_output(raw, excerpt)
                except ValueError:
                    continue
                for requirement, name in parsed.items():
                    votes[requirement][name] += 1

            for heading in batch:
                requirement = heading.split(maxsplit=1)[0]
                ranked = votes[requirement].most_common(1)
                if ranked and ranked[0][1] >= 2:
                    name = ranked[0][0]
                else:
                    prompt = few_shot_prompt(heading)
                    raw = generate(prompt)
                    records.append((f"{path.name}, recommendation {requirement}", "few-shot", prompt, raw))
                    try:
                        name = _parse_output(raw, heading).get(requirement)
                    except ValueError:
                        name = None
                    if not name and len(votes[requirement]) == 1:
                        name = ranked[0][0]
                if name:
                    requirements_by_name[name].add(requirement)
                else:
                    print(f"{path.name}: review recommendation {requirement}: {heading}",
                          file=sys.stderr)
        if not requirements_by_name:
            dump_outputs(records, Path(output_dir) / "outputs.txt")
            raise ValueError(f"No key data elements were extracted from {path.name}.")
        results[path.stem] = {
            f"element{index}": {
                "name": name,
                "requirements": sorted(requirements, key=lambda req: tuple(map(int, req.split(".")))),
            }
            for index, (name, requirements) in enumerate(sorted(requirements_by_name.items()), 1)
        }

    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    for stem, mapping in results.items():
        lines = []
        for key, element in mapping.items():
            lines.append(f"{key}:")
            lines.append("  name: " + json.dumps(element["name"], ensure_ascii=False))
            lines.append("  requirements:")
            lines.extend("    - " + json.dumps(req) for req in element["requirements"])
        (output_dir / f"{stem}-kdes.yaml").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return results, records


def dump_outputs(records, destination):
    """Write the model name, prompt, style, and raw response for each call."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    sections = [
        f"Document: {source}\n*LLM Name*\n{MODEL}\n*Prompt Used*\n{prompt}\n"
        f"*Prompt Type*\n{style}\n*LLM Output*\n{raw}"
        for source, style, prompt, raw in records
    ]
    destination.write_text("\n\n".join(sections) + "\n", encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("task1-output"))
    args = parser.parse_args()
    try:
        _, records = extract_kdes(validate_inputs(args.first, args.second), args.output_dir)
        dump_outputs(records, args.output_dir / "outputs.txt")
    except ValueError as error:
        parser.exit(1, f"{error}\n")


