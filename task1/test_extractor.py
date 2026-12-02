import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock

import extractor


class ExtractorTests(unittest.TestCase):
    def test_validate_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            bad = Path(directory) / "bad.pdf"
            bad.write_text("not a PDF")
            with self.assertRaisesRegex(ValueError, "Invalid PDF signature"):
                extractor.validate_inputs(bad, bad)

    def test_zero_shot_prompt(self):
        prompt = extractor.zero_shot_prompt("1.1 Configure logging")
        self.assertIn("1.1 Configure logging", prompt)
        self.assertNotIn("Example output", prompt)

    def test_few_shot_prompt(self):
        prompt = extractor.few_shot_prompt("1.1 Configure logging")
        self.assertIn("Example output", prompt)
        self.assertIn("1.1 Configure logging", prompt)

    def test_chain_of_thought_prompt(self):
        prompt = extractor.chain_of_thought_prompt("1.1 Configure logging")
        self.assertIn("Finally verify", prompt)
        self.assertIn("1.1 Configure logging", prompt)

    def test_extract_kdes(self):
        documents = [
            (Path("docker-cis-v0.pdf"), ["CIS Docker Benchmark\nv1.6.0", "1.1 Configure logging (Manual)\nProfile Applicability:"]),
            (Path("docker-cis-v1.pdf"), ["1.1 Configure logging (Manual)\nProfile Applicability:\n1.2 Restrict logging (Automated)\nProfile Applicability:"]),
        ]
        generate = Mock(side_effect=[
            '{"1.1":"logging"}', '{"1.1":"Logging","9.9":"unrelated"}', '{"1.1":"logging"}',
            '{"1.1":"logging","1.2":"socket"}',
            '{"1.1":"Logging","1.2":"1.2"}',
            '{"1.1":"logging","1.2":"CIS-1.2"}',
            '{"1.2":"logging"}',
        ])
        with tempfile.TemporaryDirectory() as directory:
            results, records = extractor.extract_kdes(documents, directory, generate)
            self.assertEqual(len(records), 7)
            self.assertEqual(generate.call_count, 7)
            self.assertIn("recommendation 1.2", records[-1][0])
            self.assertNotIn("1.1 Configure logging", records[-1][2])
            for stem in results:
                self.assertTrue(Path(directory, f"{stem}-kdes.yaml").is_file())
            output = Path(directory, "docker-cis-v1-kdes.yaml").read_text(encoding="utf-8")
            self.assertEqual(output, 'element1:\n  name: "logging"\n  requirements:\n    - "1.1"\n    - "1.2"\n')
            self.assertEqual(
                results["docker-cis-v1"]["element1"],
                {"name": "logging", "requirements": ["1.1", "1.2"]},
            )

    def test_dump_outputs(self):
        record = ("input.pdf, page 1", "zero-shot", "Extract KDEs", '{"logging":["1.1"]}')
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory, "outputs.txt")
            extractor.dump_outputs([record], destination)
            self.assertEqual(
                destination.read_text(encoding="utf-8"),
                'Document: input.pdf, page 1\n*LLM Name*\ngoogle/gemma-3-1b-it\n'
                '*Prompt Used*\nExtract KDEs\n*Prompt Type*\nzero-shot\n'
                '*LLM Output*\n{"logging":["1.1"]}\n',
            )


if __name__ == "__main__":
    unittest.main()

