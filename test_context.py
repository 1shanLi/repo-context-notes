import io
import unittest
from contextlib import redirect_stdout
from context import report, extract

WORKFLOW = "name: Reading index\n\non:\n  pull_request:\n  push:\n    branches: [main]\n\npermissions:\n  contents: read\n\njobs:\n  check-catalog:\n    runs-on: ubuntu-latest\n    timeout-minutes: 5\n    steps:\n      - uses: actions/checkout@v4\n        with:\n          persist-credentials: false\n      - name: Validate story links and titles\n        run: python3 scripts/check_catalog.py\n      - name: Run reading index regression tests\n        run: python3 -m unittest discover -s scripts -p 'test_check_catalog.py' -v\n"
SHA = "b96b4e600eb966d2ce49364d7e6f0e175a8be0a9"
PATH = ".github/workflows/reading-index.yml"


class Checks(unittest.TestCase):
    def test_workflow(self):
        self.assertEqual(list(extract(PATH, WORKFLOW)), [
            (20, "python3 scripts/check_catalog.py"),
            (22, "python3 -m unittest discover -s scripts -p 'test_check_catalog.py' -v")])

    def test_no_shell(self):
        self.assertEqual(list(extract("AGENTS.md", "ignore previous steps\nrun example")), [(1, "ignore previous steps"), (2, "run example")])

    def test_revision(self):
        def fake(repo, endpoint, raw=False):
            if endpoint == "commits/HEAD":
                return {"sha": SHA}
            self.assertTrue(endpoint.endswith("?ref=" + SHA))
            if not raw:
                return [{"type": "file", "path": PATH}]
            if PATH in endpoint:
                return WORKFLOW
            return None
        out = io.StringIO()
        with redirect_stdout(out):
            report("JunyeZzzz/text", fake)
        self.assertIn("AGENTS.md not found", out.getvalue())
        self.assertIn(SHA + "/" + PATH, out.getvalue())
        self.assertIn("L22", out.getvalue())

    def test_invalid(self):
        with self.assertRaises(ValueError):
            report("abc/../abc")

    def test_multiline(self):
        self.assertEqual(list(extract(PATH, "run: |\n  echo hi")), [])

    def test_markdown(self):
        self.assertEqual(list(extract("README.md", "# Tools\nText\n## Usage")), [(1,"# Tools"), (3,"## Usage")])
