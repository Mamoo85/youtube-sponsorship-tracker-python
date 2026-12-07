"""Offline tests: a fake Apify client replays real actor rows from examples/sample_rows.json.

Nothing here calls Apify. Run with:  python -m unittest discover -s tests -v
"""
import contextlib
import csv
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import sponsorships as script  # noqa: E402

ROWS = json.loads((ROOT / "examples" / "sample_rows.json").read_text(encoding="utf-8"))["rows"]
# Input field names the actor accepts (from its published input schema).
ACTOR_INPUT_FIELDS = set(["autoProxyFallback", "brands", "channels", "includeAffiliateReviews", "keywords", "maxConcurrency", "maxItems", "maxRuntimeSeconds", "maxVideos", "minConfidence", "onlyNew", "proxyConfiguration", "publishedAfter", "resolveShortLinks", "searchSort", "startUrls", "stateStoreName"])
ARGV = ["--brand", "NordVPN"]


class FakeClient:
    """Stands in for ApifyClient. `run` is what actor().call() returns."""

    last_input = None

    def __init__(self, run):
        self._run = run

    def actor(self, actor_id):
        assert actor_id == script.ACTOR_ID
        outer = self

        class _Actor:
            def call(self, run_input):
                FakeClient.last_input = run_input
                return outer._run

        return _Actor()

    def dataset(self, dataset_id):
        assert dataset_id == "ds1"
        return types.SimpleNamespace(iterate_items=lambda: iter(ROWS))


def run_main(run, extra_argv=()):
    out = io.StringIO()
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "out.csv")
        argv = ["prog", *ARGV, *extra_argv, "--csv", path]
        with mock.patch.object(script, "ApifyClient", lambda token: FakeClient(run)), \
             mock.patch.object(sys, "argv", argv), \
             mock.patch.dict(os.environ, {"APIFY_TOKEN": "test"}), \
             contextlib.redirect_stdout(out):
            script.main()
        with open(path, encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
    return rows, out.getvalue()


class ScriptTests(unittest.TestCase):
    def test_dict_run_client_1x_2x(self):
        rows, printed = run_main({"status": "SUCCEEDED", "defaultDatasetId": "ds1"})
        self.assertEqual(len(rows), len(ROWS))
        self.assertEqual(list(rows[0].keys()), script.CSV_FIELDS)
        self.assertTrue(printed.strip())
        print("\n--- printed summary ---\n" + printed)

    def test_model_run_client_3x(self):
        status = types.SimpleNamespace(value="SUCCEEDED")
        run = types.SimpleNamespace(status=status, default_dataset_id="ds1")
        rows, _ = run_main(run)
        self.assertEqual(len(rows), len(ROWS))

    def test_only_real_input_fields(self):
        run_main({"status": "SUCCEEDED", "defaultDatasetId": "ds1"}, ["--channel", "@9to5Google", "--keyword", "tech podcast", "--published-after", "6 months", "--only-new", "--max", "50"])
        unknown = set(FakeClient.last_input) - ACTOR_INPUT_FIELDS
        self.assertFalse(unknown, f"unknown actor input fields: {unknown}")

    def test_csv_fields_exist_in_rows(self):
        seen = set().union(*(r.keys() for r in ROWS))
        self.assertFalse(set(script.CSV_FIELDS) - seen)

    def test_failed_run_exits(self):
        with self.assertRaises(SystemExit):
            run_main({"status": "FAILED", "defaultDatasetId": "ds1"})

    def test_help(self):
        r = subprocess.run([sys.executable, str(ROOT / (script.__name__ + ".py")), "--help"],
                           capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("usage", r.stdout.lower())


if __name__ == "__main__":
    unittest.main()
