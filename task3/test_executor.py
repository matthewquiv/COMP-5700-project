import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

import pandas as pd

import executor


class ExecutorTests(unittest.TestCase):
    def test_load_differences(self):
        with tempfile.TemporaryDirectory() as directory:
            names = Path(directory, "names.txt")
            pairs = Path(directory, "pairs.txt")
            names.write_text("docker.sock\n", encoding="utf-8")
            pairs.write_text("('docker.sock', '1.1.9')\n", encoding="utf-8")
            self.assertEqual(executor.load_differences(names, pairs),
                             ({"docker.sock"}, {("docker.sock", "1.1.9")}))

    def test_map_rules(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory, "rules.txt")
            for names, pairs, expected in (
                (set(), set(), "NO DIFFERENCES FOUND"),
                ({"docker.sock"}, {("docker.sock", "1.1.9")}, "NO MAPPING FOUND"),
                ({"container user"}, {("container user", "4.1")}, "DL3002"),
            ):
                self.assertEqual(executor.map_rules(names, pairs, output), [expected])
                self.assertEqual(output.read_text(encoding="utf-8"), expected + "\n")

    def test_run_hadolint(self):
        with tempfile.TemporaryDirectory() as directory:
            dataset = Path(directory, "dockerfiles.zip")
            rules = Path(directory, "rules.txt")
            with ZipFile(dataset, "w") as archive:
                archive.writestr("project/Dockerfile", "FROM ubuntu\n")
                archive.writestr("project/README.md", "ignored")
            diagnostics = [{"code": "DL3006", "level": "warning"},
                           {"code": "DL3002", "level": "warning"}]
            completed = subprocess.CompletedProcess([], 0, json.dumps(diagnostics).encode(), b"")
            with patch("executor.subprocess.run", return_value=completed) as run:
                rules.write_text("NO MAPPING FOUND\n", encoding="utf-8")
                all_findings = executor.run_hadolint(rules, dataset)
                self.assertEqual(set(all_findings.RULEID), {"DL3002", "DL3006"})
                self.assertNotIn("--ignore", run.call_args.args[0])
                self.assertEqual(run.call_args.kwargs["input"], b"FROM ubuntu\n")
                rules.write_text("DL3002\n", encoding="utf-8")
                selected = executor.run_hadolint(rules, dataset)
                self.assertEqual(selected.RULEID.tolist(), ["DL3002"])
                self.assertIn("DL3006", run.call_args.args[0])
                self.assertEqual(run.call_count, 2)

    def test_write_scan_csv(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory, "results.csv")
            findings = pd.DataFrame(
                [("app/Dockerfile", "warning", "DL3006")] * 2,
                columns=executor.COLUMNS[:3],
            )
            executor.write_scan_csv(findings, output)
            self.assertEqual(output.read_text(encoding="utf-8"),
                             "FilePath,DefaultSeverity,RULEID,COUNT\napp/Dockerfile,warning,DL3006,2\n")


if __name__ == "__main__":
    unittest.main()

