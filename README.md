# COMP-5700 Project

Compare Docker CIS benchmark versions and scan Dockerfiles with Hadolint. Task 1 uses **Google Gemma 3 1B IT** (`google/gemma-3-1b-it`).

## Team

Matthew Quivey | mrq0003@auburn.edu | 904317312

## Set up the runtime

From the repository root in Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -c "from huggingface_hub import login; login()"
```

Use Python 3.11 or 3.12. Request access to the [Gemma model](https://huggingface.co/google/gemma-3-1b-it) before signing in. Install [Hadolint](https://github.com/hadolint/hadolint/releases) and download the benchmark PDFs and Dockerfiles ZIP from the [course assignment](https://github.com/paser-group/continuous-secsoft/tree/master/ssp-fall26/project).

## Build and run

```powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.0
.\build.ps1 -Python .\.venv\Scripts\python.exe
.\dist\COMP-5700-project.exe .\docker-cis-v0.pdf .\docker-cis-v1.pdf .\dockerfiles.zip `
    --python .\.venv\Scripts\python.exe --hadolint .\hadolint-windows-x86_64.exe
```

The executable bundles the project source and uses the specified virtual environment for the Python dependencies. If you have activated the virtual environment, you can omit `--python`. If Hadolint is on your PATH, you can omit `--hadolint`. Build on the platform where you plan to run the executable.

Pass any two assigned PDF versions, including the same PDF twice. Identical inputs reuse one extracted YAML file. A directory of Dockerfiles also works for a local test.

| Output directory | Contents |
| --- | --- |
| `project-output/task1` | Extracted YAML mappings and the Gemma prompt and response log |
| `project-output/task2` | Element name and requirement differences |
| `project-output/task3` | Hadolint rule selection and `hadolint-results.csv` |

Use `--output-dir` to change the output root. You can also run `python pipeline.py` with the same inputs and flags except `--python`.

The public Dockerfiles in `task3/public-sample-scan/dockerfiles` are available for a smoke test. Use the official course ZIP for the assignment scan.

## Tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s task1 -v
.\.venv\Scripts\python.exe -m unittest discover -s task2 -v
.\.venv\Scripts\python.exe -m unittest discover -s task3 -v
```

GitHub Actions runs these tests on pushes and pull requests. The tests use simulated model and linter responses where needed.


### Tests after pulling

Run this once per clone or fork, after installing the Python dependencies:

```powershell
python .\setup-pull-tests.py
```

After setup, a plain `git pull` that merges or rebases changes runs all three test suites through local Git hooks. Git skips those hooks when the branch is already up to date. Use `git pull-tested` to run the tests after every successful pull, including an up-to-date pull. It accepts the same arguments as `git pull` and returns a failure status if any test suite fails.

The runner uses the repository's `.venv` when available. If you use a different Python environment, set `COMP5700_TEST_PYTHON` to that interpreter's path.
