"""Start the bundled pipeline using Python from an activated virtual environment."""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first_pdf", type=Path)
    parser.add_argument("second_pdf", type=Path)
    parser.add_argument("dockerfiles", type=Path, help="Dockerfiles ZIP or directory")
    parser.add_argument("--hadolint", default="hadolint", help="Hadolint executable or path")
    parser.add_argument("--output-dir", type=Path, default=Path("project-output"))
    parser.add_argument("--python", help="Path to the Python interpreter with project dependencies")
    args = parser.parse_args()

    environment = os.environ.copy()
    interpreter = args.python
    if interpreter is None and (venv := environment.get("VIRTUAL_ENV")):
        python_path = "Scripts/python.exe" if os.name == "nt" else "bin/python"
        interpreter = str(Path(venv) / python_path)
    if interpreter is None:
        parser.error("Activate the project virtual environment or pass --python PATH.")
    executable = shutil.which(interpreter)
    if not executable:
        parser.error(f"Python interpreter is not runnable: {interpreter}")

    if getattr(sys, "frozen", False):
        if os.name == "nt":
            import ctypes

            ctypes.windll.kernel32.SetDllDirectoryW(None)
        elif "LD_LIBRARY_PATH_ORIG" in environment:
            environment["LD_LIBRARY_PATH"] = environment["LD_LIBRARY_PATH_ORIG"]
        else:
            environment.pop("LD_LIBRARY_PATH", None)

    pipeline = Path(__file__).with_name("pipeline.py")
    command = [executable, str(pipeline), str(args.first_pdf), str(args.second_pdf),
               str(args.dockerfiles), "--hadolint", args.hadolint, "--output-dir", str(args.output_dir)]
    try:
        return subprocess.run(command, env=environment, check=False).returncode
    except OSError as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    sys.exit(main())

