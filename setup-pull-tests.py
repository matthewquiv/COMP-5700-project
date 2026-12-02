"""Enable the COMP-5700 pull tests in the current repository clone."""

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOOKS_PATH = ".githooks"
PULL_ALIAS = '!f() { COMP5700_SKIP_PULL_HOOK=1 git pull "$@" && sh .githooks/run-tests; }; f'


def git(*args, check=True):
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True,
                          text=True, check=check)


def main():
    root = Path(git("rev-parse", "--show-toplevel").stdout.strip()).resolve()
    if root != ROOT:
        raise SystemExit("Run setup-pull-tests.py from a clone of COMP-5700-project.")

    settings = {"core.hooksPath": HOOKS_PATH, "alias.pull-tested": PULL_ALIAS}
    for key, expected in settings.items():
        existing = git("config", "--get", key, check=False)
        if existing.returncode == 0 and existing.stdout.strip() != expected:
            raise SystemExit(f"An existing Git setting for {key} would be replaced. Review it first.")
        if existing.returncode not in (0, 1):
            raise SystemExit(existing.stderr.strip() or f"Could not inspect {key}.")

    if git("config", "--get", "core.hooksPath", check=False).returncode == 1:
        default_hooks = Path(git("rev-parse", "--path-format=absolute", "--git-path", "hooks").stdout.strip())
        if default_hooks.is_dir() and any(path.is_file() and not path.name.endswith(".sample")
                                          for path in default_hooks.iterdir()):
            raise SystemExit("This clone already has local Git hooks. Review them before switching hook paths.")

    for key, value in settings.items():
        git("config", "--local", key, value)
    print("Pull tests enabled. Use git pull-tested to test every successful pull.")


if __name__ == "__main__":
    main()
