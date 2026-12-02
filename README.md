# Docker CIS Benchmark Comparison

This course project extracts Docker CIS recommendation mappings with Google Gemma 3 1B IT, compares two benchmark versions, and uses Hadolint to scan Dockerfiles.

Use Python 3.11 or 3.12 in a virtual environment. Install the Python dependencies with `python -m pip install -r requirements.txt`. Fetch the benchmark PDFs and Dockerfiles ZIP from the course assignment. Install Hadolint separately and authenticate to Hugging Face with an account that has access to `google/gemma-3-1b-it`.

Run the following from the repository root:

```text
python task1/extractor.py docker-cis-v0.pdf docker-cis-v1.pdf
python task2/comparator.py task1-output/docker-cis-v0-kdes.yaml task1-output/docker-cis-v1-kdes.yaml
python task3/executor.py task2-output/element-name-differences.txt task2-output/element-requirement-differences.txt dockerfiles.zip
```

If Hadolint is outside your PATH, pass `--hadolint` with its executable path to Task 3.

Run the tests with:

```text
python -m unittest discover -s task1 -v
python -m unittest discover -s task2 -v
python -m unittest discover -s task3 -v
```

