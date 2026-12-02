import tempfile
import unittest
from pathlib import Path

import comparator


class ComparatorTests(unittest.TestCase):
    def test_load_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            first = Path(directory, "first.yaml")
            second = Path(directory, "second.yaml")
            first.write_text(
                'element1:\n  name: "docker socket"\n  requirements:\n    - "3.15"\n'
                'element2:\n  name: "daemon.json"\n  requirements:\n    - "3.17"\n',
                encoding="utf-8",
            )
            second.write_text(
                'element7:\n  name: "docker socket"\n  requirements:\n    - "3.16"\n',
                encoding="utf-8",
            )
            self.assertEqual(
                comparator.load_inputs(first, second),
                ({"docker socket": {"3.15"}, "daemon.json": {"3.17"}}, {"docker socket": {"3.16"}}),
            )
            second.write_text('element7:\n  name: "docker socket"\n', encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "expected the YAML schema"):
                comparator.load_inputs(first, second)

    def test_compare_element_names(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory, "names.txt")
            first = {"daemon.json": {"3.17"}, "docker socket": {"3.16"}}
            second = {"docker socket": {"5.32"}, "bridge network": {"2.2"}}
            self.assertEqual(comparator.compare_element_names(first, second, output),
                             ["bridge network", "daemon.json"])
            self.assertEqual(output.read_text(encoding="utf-8"), "bridge network\ndaemon.json\n")
            self.assertEqual(comparator.compare_element_names(first, first, output), [])
            self.assertEqual(output.read_text(encoding="utf-8"),
                             "NO DIFFERENCES IN REGARDS TO ELEMENT NAMES\n")

    def test_compare_element_requirements(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory, "requirements.txt")
            first = {"docker socket": {"3.15", "3.16"}, "daemon.json": {"3.17"}}
            second = {"docker socket": {"3.15", "5.32"}, "socket permissions": {"3.16"}}
            self.assertEqual(
                comparator.compare_element_requirements(first, second, output),
                [("daemon.json", "3.17"), ("docker socket", "3.16"),
                 ("docker socket", "5.32"), ("socket permissions", "3.16")],
            )
            self.assertEqual(output.read_text(encoding="utf-8"),
                             "('daemon.json', '3.17')\n('docker socket', '3.16')\n"
                             "('docker socket', '5.32')\n('socket permissions', '3.16')\n")
            self.assertEqual(comparator.compare_element_requirements(first, first, output), [])
            self.assertEqual(output.read_text(encoding="utf-8"),
                             "NO DIFFERENCES IN REGARDS TO ELEMENT REQUIREMENTS\n")


if __name__ == "__main__":
    unittest.main()

