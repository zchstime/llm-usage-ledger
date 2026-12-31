import contextlib
import csv
import io
import json
import tempfile
import unittest
from pathlib import Path

from llm_usage_ledger.__main__ import load_csv, main


class CsvImportTests(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.addCleanup(self.tempdir.cleanup)
        self.directory = Path(self.tempdir.name)

    def test_csv_import_matches_jsonl_report(self):
        csv_path = self.directory / "usage.csv"
        jsonl_path = self.directory / "usage.jsonl"
        pricing_path = self.directory / "pricing.json"
        events = [
            {
                "model": "demo, model",
                "input_tokens": 1200,
                "output_tokens": 300,
                "timestamp": "2026-01-01T12:00:00Z",
                "project": "研究, demo",
            },
            {
                "model": "demo, model",
                "input_tokens": 5,
                "output_tokens": 2,
                "timestamp": "2026-01-02T12:00:00Z",
                "project": "default",
            },
        ]
        with csv_path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(["model", "input_tokens", "output_tokens", "timestamp", "project"])
            writer.writerow(["demo, model", "1200", "300", "2026-01-01T12:00:00Z", "研究, demo"])
            writer.writerow(["demo, model", "5", "2", "2026-01-02T12:00:00Z", ""])

        parsed = load_csv(csv_path)
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["model"], "demo, model")
        self.assertEqual(parsed[0]["project"], "研究, demo")
        self.assertEqual(parsed[0]["timestamp"], "2026-01-01T12:00:00Z")
        self.assertEqual(parsed[1]["project"], "default")
        for row in parsed:
            self.assertIs(type(row["input_tokens"]), int)
            self.assertIs(type(row["output_tokens"]), int)
        self.assertEqual(parsed[0]["input_tokens"], 1200)
        self.assertEqual(parsed[1]["output_tokens"], 2)

        jsonl_path.write_text(
            "".join(json.dumps(event, ensure_ascii=False) + "\n" for event in events),
            encoding="utf-8",
        )
        pricing_path.write_text(
            json.dumps({"demo, model": {"input_per_million": 2, "output_per_million": 4}}),
            encoding="utf-8",
        )
        reports = []
        for path in (csv_path, jsonl_path):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                main(["report", str(path), "--pricing", str(pricing_path)])
            reports.append(output.getvalue())
        self.assertEqual(reports[0], reports[1])
        self.assertIn("研究, demo / demo, model", reports[0])
        self.assertIn("default / demo, model", reports[0])

    def test_quoted_project_stays_in_one_markdown_cell(self):
        path = self.directory / "events.CSV"
        pricing = self.directory / "rates.json"
        output = self.directory / "report.md"
        path.write_text(
            'project,model,input_tokens,output_tokens\n"研究|A\nB",模型,1000,0\n',
            encoding="utf-8",
        )
        pricing.write_text('{"模型": {"input_per_million": 2}}', encoding="utf-8")
        main(["report", str(path), "--pricing", str(pricing), "--output", str(output)])
        report = output.read_text(encoding="utf-8")
        self.assertIn(r"| 研究\|A<br>B / 模型 | 1 | 1,000 | 0 | $0.0020 |", report)

    def test_malformed_records_do_not_create_a_report(self):
        path = self.directory / "usage.csv"
        output = self.directory / "report.md"
        pricing = self.directory / "pricing.json"
        pricing.write_text("{}", encoding="utf-8")
        for row in ("demo,1", "demo,1,2,3", ",1,2", '"unterminated,1,2'):
            with self.subTest(row=row):
                path.write_text(f"model,input_tokens,output_tokens\n{row}\n", encoding="utf-8")
                errors = io.StringIO()
                with contextlib.redirect_stderr(errors), self.assertRaises(SystemExit) as caught:
                    main(["report", str(path), "--pricing", str(pricing), "--output", str(output)])
                self.assertEqual(caught.exception.code, 2)
                self.assertIn("error:", errors.getvalue())
                self.assertFalse(output.exists())

    def test_required_columns_are_validated(self):
        path = self.directory / "usage.csv"
        for contents in (
            "input_tokens,output_tokens\n1,2\n",
            "model,output_tokens\ndemo,2\n",
            "model,input_tokens\ndemo,1\n",
            "model,input_tokens,output_tokens,model\ndemo,1,2,other\n",
        ):
            with self.subTest(contents=contents):
                path.write_text(contents, encoding="utf-8")
                with self.assertRaises(ValueError):
                    load_csv(path)

    def test_invalid_token_counts_are_rejected(self):
        path = self.directory / "usage.csv"
        for input_tokens, output_tokens in (
            ("-1", "2"),
            ("1", "-2"),
            ("not-a-number", "2"),
            ("1", "1.5"),
            ("", "2"),
        ):
            with self.subTest(input_tokens=input_tokens, output_tokens=output_tokens):
                with path.open("w", encoding="utf-8", newline="") as stream:
                    writer = csv.writer(stream)
                    writer.writerow(["model", "input_tokens", "output_tokens"])
                    writer.writerow(["demo", input_tokens, output_tokens])
                with self.assertRaises(ValueError):
                    load_csv(path)

    def test_optional_columns_can_be_omitted(self):
        path = self.directory / "usage.csv"
        path.write_text("model,input_tokens,output_tokens\ndemo,10,0\n", encoding="utf-8")
        parsed = load_csv(path)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["project"], "default")
        self.assertEqual(parsed[0]["input_tokens"], 10)
        self.assertEqual(parsed[0]["output_tokens"], 0)


if __name__ == "__main__":
    unittest.main()
