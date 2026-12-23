"""Check the published links and run the examples from a standalone copy."""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAMES = {"did-i-say-that", "just-this", "messy-excel"}


class DistributionTests(unittest.TestCase):
    def test_skill_entry_points(self):
        skills = ROOT / "skills"
        self.assertEqual({p.parent.name for p in skills.glob("*/SKILL.md")}, NAMES)
        for name in NAMES:
            with self.subTest(skill=name):
                folder = skills / name
                doc = (folder / "SKILL.md").read_text(encoding="utf-8")
                self.assertTrue(doc.startswith("---\n"))
                front, end, body = doc[4:].partition("\n---\n")
                self.assertTrue(end and body.strip())
                self.assertIn("name: " + name, front.splitlines())
                self.assertRegex(front, r'(?m)^description: "\S.+?"$')
                config = (folder / "agents/openai.yaml").read_text(encoding="utf-8")
                self.assertIn("$" + name, config)
                scripts = re.findall(r"scripts/([\w-]+\.py)", body)
                self.assertTrue(scripts)
                for script in scripts:
                    self.assertTrue((folder / "scripts" / script).is_file(), script)

    def test_local_links_and_illustration(self):
        docs = list(ROOT.glob("*.md"))
        for directory in ("skills", "docs", ".github"):
            docs.extend((ROOT / directory).rglob("*.md"))
        for doc in docs:
            for link in re.findall(r"\]\(([^)\s]+)\)", doc.read_text(encoding="utf-8")):
                if link.startswith(("https://", "http://", "mailto:")):
                    continue
                with self.subTest(path=doc.name, link=link):
                    path, _, anchor = link.partition("#")
                    target = (doc.parent / path).resolve() if path else doc
                    self.assertTrue(target.is_relative_to(ROOT) and target.exists())
                    if anchor:
                        headings = re.findall(r"(?m)^#+ (.+)$", target.read_text(encoding="utf-8"))
                        self.assertIn(anchor, {h.lower().replace(" ", "-") for h in headings})
        graphic = ET.parse(ROOT / "docs/audit.svg").getroot()
        self.assertEqual(graphic.tag, "{http://www.w3.org/2000/svg}svg")

    def test_portable_demo_from_another_directory(self):
        with tempfile.TemporaryDirectory() as temp:
            dest = Path(temp) / "Tiny Skeptic"
            (dest / "tools").mkdir(parents=True)
            shutil.copy2(ROOT / "tools/demo.py", dest / "tools")
            shutil.copytree(ROOT / "examples", dest / "examples")
            for name in NAMES:
                shutil.copytree(ROOT / "skills" / name, dest / "skills" / name,
                                ignore=shutil.ignore_patterns("__pycache__"))
            cmd = [sys.executable, str(dest / "tools/demo.py"), "--out", "demo results"]
            run = subprocess.run(cmd, cwd=temp, capture_output=True, encoding="utf-8", timeout=60)
            self.assertEqual(run.returncode, 0, run.stderr)
            result = json.loads(run.stdout)
            self.assertTrue(result["quotes"]["evidence_valid"])
            self.assertEqual([result["quotes"][k] for k in ("claims", "findings", "quotes")],
                             [3, 4, 6])
            self.assertEqual(result["correct"]["counts"], {"allowed": 8})
            self.assertEqual(result["drift"]["counts"], {"allowed": 7, "unexpected": 2, "unmet": 1})
            report = Path(temp) / "demo results" / "drift.json"
            original = report.read_bytes()
            samples = json.loads(original)["samples"]
            self.assertEqual({(x["sheet"], x["at"], x["field"]) for x in samples["unexpected"]},
                             {("Lookup", "", "sheet.exists"), ("Data", "E2", "formula")})
            self.assertEqual(samples["unmet"][0]["at"], "H1")
            self.assertEqual(result["fixture"], {"verified": True, "records": 1000,
                                                 "fields": 8000, "cell_changes": 250,
                                                 "layout_cases": 5})
            retry = subprocess.run(cmd, cwd=temp, capture_output=True, timeout=30)
            self.assertEqual(retry.returncode, 2)
            self.assertEqual(report.read_bytes(), original)
