"""Exercise the loopback UI's public operations with real synthetic workbooks."""
import base64
from http.client import HTTPConnection
from io import BytesIO
import json
from pathlib import Path
import re
import sys
from threading import Thread
import unittest
from zipfile import ZipFile
from xml.etree import ElementTree

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import studio


class LocalToolsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = studio.create_server()
        cls.thread = Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.policy = json.loads((ROOT / "examples/font-only.json").read_text(encoding="utf-8"))
        cls.options = dict(rows=50, percent=29, seed=42, locale="zh", layout="report",
                           kinds=["zero_width", "number_text"])

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(5)

    def call(self, path, data=None, headers=None, status=200):
        host = self.server.authority
        conn = HTTPConnection(host, timeout=12)
        try:
            request_headers = {"Content-Type": "application/json", "X-TinySkeptic": self.server.key,
                               "Origin": "http://" + host}
            request_headers.update(headers or {})
            body = json.dumps(data).encode() if data is not None else None
            conn.request("POST" if body is not None else "GET", path, body, request_headers)
            response = conn.getresponse()
            raw = response.read()
            self.assertEqual(status, response.status, raw[:120])
            self.assertEqual(response.getheader("Cache-Control"), "no-store")
            if response.getheader("Content-Type").startswith("text/html"):
                return raw.decode()
            return json.loads(raw)
        finally:
            conn.close()

    def test_offline_page_and_local_session(self):
        source = (ROOT / "start.html").read_text(encoding="utf-8")
        self.assertIn('name="studio-key" content=""', source)
        self.assertNotRegex(source, r'(?i)<(?:script|link|img)\b[^>]+(?:src|href)\s*=')
        page = self.call("/")
        self.assertIn('name="studio-key" content="' + self.server.key + '"', page)
        self.assertNotIn(self.server.key, source)
        self.call("/studio.py", status=404)
        self.call("/", headers={"Host": "wrong.invalid"}, status=404)

    def test_reject_unrelated_requests(self):
        for headers in [{"Host": "wrong.invalid"}, {"Origin": "https://elsewhere.invalid"},
                        {"X-TinySkeptic": "wrong"}, {"Content-Type": "text/plain"}]:
            with self.subTest(header=list(headers)):
                self.call("/generate", self.options, headers=headers, status=403)
        self.call("/unknown", {}, status=404)
        self.call("/generate", {"payload": "x" * 4096}, status=413)
        self.call("/example", {"filename": "not-accepted"}, status=400)

    def test_demo_workbooks_and_real_audit(self):
        result = self.call("/example", {})
        self.assertEqual(result["report"]["counts"], {"allowed": 7, "unexpected": 2, "unmet": 1})
        with ZipFile(BytesIO(base64.b64decode(result["archive"]))) as pack:
            self.assertEqual(set(pack.namelist()), {"before.xlsx", "drift.xlsx", "correct.xlsx"})
            before, drift, correct = [base64.b64encode(pack.read(n + ".xlsx")).decode()
                                      for n in ("before", "drift", "correct")]
        payload = dict(before=before, after=drift, policy=self.policy)
        self.assertEqual(self.call("/audit", payload), result["report"])
        good = self.call("/audit", dict(payload, after=correct))
        self.assertEqual((good["status"], good["counts"]), ("pass", {"allowed": 8}))
        neutral = self.call("/audit", dict(payload, policy=None))
        self.assertEqual(neutral["status"], "different")
        hidden = self.call("/audit", dict(payload, hide=True))
        for rows in hidden["samples"].values():
            for row in rows:
                self.assertEqual(set(row), {"field", "at", "sheet"})
        unknown = {"expect": [dict(self.policy["expect"][0], sheet="No such sheet")]}
        self.assertEqual(self.call("/audit", dict(payload, policy=unknown), status=400)["error"], "sheet")
        self.assertEqual(self.call("/audit", dict(payload, policy={"expect": []}),
                                   status=400)["error"], "policy")

    def test_bad_files_are_not_echoed(self):
        self.assertEqual(self.call("/audit", {}, status=400)["error"], "files")
        sample = base64.b64encode(b"private test content").decode()
        self.assertEqual(self.call("/audit", {"before": sample, "after": sample}, status=400),
                         {"error": "workbook"})

    def test_export_has_the_verified_workbooks_and_key(self):
        result = self.call("/generate", self.options)
        self.assertEqual(result["summary"], {"records": 50, "fields": 400, "cell_changes": 15,
                                             "layout_cases": 5, "verified": True})
        with ZipFile(BytesIO(base64.b64decode(result["archive"]))) as pack:
            self.assertEqual(set(pack.namelist()), {"clean.xlsx", "messy.xlsx", "answer-key.json"})
            self.assertIsNone(pack.testzip())
            key = json.loads(pack.read("answer-key.json"))
            self.assertEqual(key["counts"], result["counts"])
            self.assertEqual({c["kind"] for c in key["cells"]}, set(self.options["kinds"]))

    def test_invalid_and_impossible_settings_are_actionable(self):
        for changes, error in [({"rows": 2}, "layout"), ({"rows": 5001}, "options"),
                               ({"seed": False}, "options"), ({"percent": -1}, "options"),
                               ({"kinds": ["missing", "missing"]}, "options"),
                               ({"kinds": ["same_name"], "percent": 100}, "duplicate")]:
            with self.subTest(options=changes):
                actual = self.call("/generate", dict(self.options, **changes), status=400)
                self.assertEqual(actual, {"error": error})

    def test_busy_returns_a_clear_message(self):
        with self.server.busy:
            self.assertEqual(self.call("/example", {}, status=409), {"error": "busy"})

    def test_bilingual_diagrams_are_readable_offline(self):
        for suffix in ("", ".zh-CN"):
            readme = (ROOT / ("README" + suffix + ".md")).read_text(encoding="utf-8")
            for base in ("source", "audit", "fixture"):
                image = "docs/" + base + suffix + ".svg"
                self.assertIn("](" + image + ")", readme)
                svg = ElementTree.parse(ROOT / image)
                for tag in ("title", "desc"):
                    self.assertTrue(svg.findtext("{http://www.w3.org/2000/svg}" + tag))
                self.assertFalse(any(node.tag.endswith("script") for node in svg.iter()))

    def test_documented_examples_work_with_the_real_parsers(self):
        sys.path.insert(0, str(ROOT / "skills" / "did-i-say-that" / "scripts"))
        self.addCleanup(sys.path.pop, 0)
        from check_quotes import verify
        from compare import parse_policy
        def examples(path):
            doc = (ROOT / "skills" / path).read_text(encoding="utf-8")
            return [json.loads(raw) for raw in re.findall(r"```json\n(.*?)\n```", doc, re.S)]

        transcript, report = examples("did-i-say-that/references/evidence.md")
        self.assertTrue(verify(transcript, report)["evidence_valid"])
        for name in ("policy.zh-CN.md", "policy.md"):
            policies = examples("just-this/references/" + name)
            self.assertTrue(policies)
            for policy in policies:
                allow, expect = parse_policy(policy, {"Data"})
                self.assertTrue(allow or expect)


if __name__ == "__main__":
    unittest.main()
