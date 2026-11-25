import hashlib
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

NL = chr(10)

SCRIPT = Path(__file__).resolve().parent.parent / "skills" / "deep-sleep" / "scripts" / "sleep.py"
SPEC = importlib.util.spec_from_file_location("sleep", SCRIPT)
sleep = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(sleep)

FILES = {
    "wiki/index.md": "# Knowledge Base Index\n\n## topic\n\n| Article | Summary | Updated |\n|---|---|---|\n"
                     "| [A](topic/a.md) | a | 2026-11-01 |\n| [B](topic/b.md) | b | 2026-09-30 |\n\n"
                     "## planning\n\n| Article | Summary | Updated |\n|---|---|---|\n| [Planning](planning/index.md) | p | 2026-11-01 |\n",
    "wiki/log.md": "# Wiki Log\n\n## [2026-09-01] ingest | Legacy\n- Disposition: New\n\n"
                   "## [2026-11-02] ingest | Delivered B\n<!-- wiki-log-id: 2026-11-02T120000000000Z-" + "a" * 32 + " -->\n"
                   "- Updated: wiki/topic/b.md\n",
    "wiki/planning/index.md": "# Planning Index\n\n## Closed\n\n| Plan | Status | Topics | Approved | Closed | Audit |\n"
                              "|---|---|---|---|---|---|\n",
    "wiki/planning/log.md": "# Planning Log\n",
    "wiki/topic/a.md": "# A\n\n> Updated: 2026-11-01\n\n## S02 Implementation Checkpoint\n\nOld old old old.\n\n"
                       "## Overview\n\nSee [B](b.md#overview), [gone](b.md#missing-anchor) and `ParseThing`.\n",
    "wiki/topic/b.md": "# B\n\n> Updated: 2026-10-01\n\nDelivery is pending.\n\n## Overview\n\nBody about [A](a.md).\n",
    "wiki/topic/c.md": "# C\n\n> Updated: 2026-10-01\n\nNobody links here.\n",
    "raw/t/source.md": "# Source\n",
}


def sha(data):
    return hashlib.sha256(data).hexdigest()


class SleepTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / "project"
        for name, text in FILES.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8", newline="\n")
        graph = self.root / "graphify-out"
        graph.mkdir()
        (graph / "graph.json").write_text(json.dumps({"nodes": [
            {"id": "n1", "label": "ParseThing()", "file_type": "code", "source_file": "internal/parse.go",
             "community": 0, "community_name": "internal / x"},
            {"id": "n2", "label": "a", "file_type": "document", "source_file": "wiki/topic/a.md",
             "community": 1, "community_name": "internal / x"}],
            "links": [{"source": "n1", "target": "n2", "confidence": "EXTRACTED"}]}), encoding="utf-8")
        (graph / "handoff-audit.json").write_text(json.dumps({"input_hashes": {
            "wiki/topic/a.md": "0" * 64, "wiki/topic/b.md": sha((self.root / "wiki/topic/b.md").read_bytes())}}),
            encoding="utf-8")
        self.memory = Path(self.temp.name) / "memory"
        self.memory.mkdir()
        (self.memory / "MEMORY.md").write_text("- [Kept](kept.md) — hook\n- [Gone](gone.md) — hook\n", encoding="utf-8")
        for name in ("kept", "loose"):
            (self.memory / f"{name}.md").write_text(
                f"---\nname: {name}\ndescription: d\nmetadata:\n  type: project\n---\n\nSee [[nowhere]].\n",
                encoding="utf-8")
        self.run_dir = Path(self.temp.name) / "run"

    def snapshot(self, **kw):
        return sleep.scan(self.root, "2026-11-25", memory=kw.get("memory"), since=kw.get("since"))

    def test_scan_finds_every_kind_of_issue(self):
        data = self.snapshot(memory=self.memory, since="2026-11-01")
        findings = data["findings"]
        self.assertEqual([s["page"] for s in findings["stale"]], ["wiki/topic/b.md"])
        self.assertIn("pending", findings["stale"][0]["phrases"])
        history = {h["page"]: h for h in findings["history"]}
        self.assertTrue(history["wiki/topic/a.md"]["history_first"])
        anchors = [(l["source"], l["fragment"]) for l in findings["refs"]["broken_anchors"]]
        self.assertEqual(anchors, [("wiki/topic/a.md", "missing-anchor")])
        self.assertEqual(findings["refs"]["unindexed"], ["wiki/topic/c.md"])
        self.assertIn("wiki/topic/c.md", findings["connect"]["orphans"])
        self.assertEqual(findings["connect"]["code_mentions"][0]["page"], "wiki/topic/a.md")
        graph = data["graphs"][0]
        self.assertEqual((graph["freshness"], graph["changed_inputs"]), ("stale", ["wiki/topic/a.md"]))
        self.assertEqual(graph["duplicate_community_labels"], {"internal / x": 2})
        self.assertEqual(data["memory"]["unindexed"], ["loose.md"])
        self.assertEqual(data["memory"]["dangling_pointers"], ["gone.md"])
        self.assertEqual(data["logs"]["wiki/log.md"]["legacy_entries"], 1)
        self.assertEqual(data["metrics"]["stale_candidates"], 1)
        self.assertTrue(0 < data["metrics"]["current_truth_share"] < 1)

    def stage(self, item_id, name, text):
        path = self.run_dir / "staged" / item_id / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def frozen(self, items):
        proposal = sleep.freeze(self.root, self.run_dir, {"schema": "deep-sleep/proposal@1", "items": items})
        path = self.run_dir / "proposal.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(proposal), encoding="utf-8")
        return path

    def approve(self, proposal, ids, message="Approve DS-01"):
        path = self.run_dir / "approval.json"
        path.write_text(json.dumps({"proposal_sha256": sha(proposal.read_bytes()), "human_message": message,
                                    "recorded_at": "2026-11-25 20:00", "approved_ids": ids}), encoding="utf-8")
        return path

    def item(self, item_id="DS-01", writes=None, **extra):
        return {"id": item_id, "module": "prune-stale", "state": "ready", "title": "Mark B historical",
                "reason": "r", "change": "c", "validation": "v", "rollback": "git revert",
                "writes": {"wiki/topic/b.md": "replace"} if writes is None else writes, **extra}

    def test_selective_apply_writes_only_the_approved_item_and_compare_proves_it(self):
        before = self.snapshot()
        self.stage("DS-01", "wiki/topic/b.md", FILES["wiki/topic/b.md"].replace("pending", "delivered"))
        self.stage("DS-02", "wiki/topic/c.md", "# C\n\nchanged\n")
        proposal = self.frozen([self.item(), self.item("DS-02", {"wiki/topic/c.md": "replace"})])
        approval = self.approve(proposal, ["DS-01"])
        with self.assertRaises(ValueError):
            sleep.gate(self.root, proposal, approval, ["DS-01", "DS-02"])
        report = sleep.apply(self.root, proposal, approval, ["DS-01"])
        self.assertEqual(report[0]["written"], ["wiki/topic/b.md"])
        self.assertIn("delivered", (self.root / "wiki/topic/b.md").read_text(encoding="utf-8"))
        self.assertEqual((self.root / "wiki/topic/c.md").read_text(encoding="utf-8"), FILES["wiki/topic/c.md"])
        after = self.snapshot()
        result = sleep.compare(before, after, ["wiki/topic/b.md"])
        self.assertEqual((result["changed"], result["unexpected"]), (["wiki/topic/b.md"], []))
        self.assertEqual(result["metrics"]["stale_candidates"]["delta"], -1)
        self.assertEqual(sleep.compare(before, after)["unexpected"], ["wiki/topic/b.md"])

    def test_gate_refuses_drift_tampering_and_unbound_approval(self):
        self.stage("DS-01", "wiki/topic/b.md", "# B\n")
        proposal = self.frozen([self.item()])
        approval = self.approve(proposal, ["DS-01"])
        staged = self.run_dir / "staged/DS-01/wiki/topic/b.md"
        staged.write_text("# tampered\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "staged content changed"):
            sleep.gate(self.root, proposal, approval, ["DS-01"])
        staged.write_text("# B\n", encoding="utf-8", newline="\n")
        target = self.root / "wiki/topic/b.md"
        target.write_bytes(target.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
        sleep.gate(self.root, proposal, approval, ["DS-01"])  # a CRLF checkout is not drift
        target.write_text("# edited meanwhile\n", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "changed since review"):
            sleep.gate(self.root, proposal, approval, ["DS-01"])
        proposal.write_text(proposal.read_text(encoding="utf-8") + " ", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "does not bind"):
            sleep.gate(self.root, proposal, approval, ["DS-01"])

    def test_freeze_protects_raw_logs_and_requires_staging(self):
        bad = [{"raw/t/source.md": "replace"}, {"wiki/log.md": "replace"}, {"wiki/topic/c.md": "teleport"},
               {"wiki/topic/new.md": "create"}, {"wiki/log.md": "rotate"}]
        for writes in bad:
            with self.subTest(writes=writes):
                with self.assertRaises(ValueError):
                    sleep.freeze(self.root, self.run_dir, {"items": [self.item(writes=writes)]})
        external = sleep.freeze(self.root, self.run_dir, {"items": [self.item(writes={}, outside_repo=True)]})
        self.assertEqual(external["items"][0]["writes"], {})
        with self.assertRaises(ValueError):
            sleep.freeze(self.root, self.run_dir, {"items": [self.item(writes={})]})
        candidate = sleep.freeze(self.root, self.run_dir, {"items": [self.item(state="candidate", writes={})]})
        self.assertEqual(candidate["items"][0]["preconditions"], {})

    def test_rotation_preserves_entries_and_seals_are_checked(self):
        before = self.snapshot()
        log = self.root / "wiki/log.md"
        text = log.read_text(encoding="utf-8")
        legacy, rest = text.split("## [2026-11-02]")
        moved = legacy.split("\n\n", 1)[1]
        segment = "# Wiki Log: sealed before 2026-10-01\n\nSealed.\n\n" + moved.rstrip("\n") + "\n"
        (self.root / "wiki/log-sealed-2026-10-01.md").write_text(segment, encoding="utf-8", newline="\n")
        seal = sha(segment.encode("utf-8"))
        log.write_text("# Wiki Log\n\n- Sealed before 2026-10-01: [log-sealed-2026-10-01.md](log-sealed-2026-10-01.md) "
                       f"<!-- wiki-log-seal sha256:{seal} -->\n\n## [2026-11-02]" + rest, encoding="utf-8", newline="\n")
        after = self.snapshot()
        allowed = ["wiki/log.md", "wiki/log-sealed-2026-10-01.md"]
        result = sleep.compare(before, after, allowed)
        self.assertEqual((result["unexpected"], result["lost_log_entries"], result["bad_seals"]), ([], {}, []))
        (self.root / "wiki/log-sealed-2026-10-01.md").write_text(segment + "edit\n", encoding="utf-8")
        self.assertEqual(len(sleep.compare(before, self.snapshot(), allowed)["bad_seals"]), 1)
        log.write_text("# Wiki Log\n", encoding="utf-8")
        self.assertEqual(sleep.compare(before, self.snapshot(), allowed)["lost_log_entries"], {"wiki/log.md": 2})

    @unittest.skipUnless(os.environ.get("WIKI_SCRIPTS"), "set WIKI_SCRIPTS to the karpathy-llm-wiki scripts folder")
    def test_apply_drives_native_wiki_helpers(self):
        before = self.snapshot()
        index = FILES["wiki/index.md"].replace("| b |", "| b, now historical |")
        self.stage("DS-01", "wiki/index.md", index)
        self.stage("DS-03", "wiki/log.md", "## [2026-11-25] maintenance | 3 approved items applied\n- Report: wiki/sleep/r.md\n")
        proposal = self.frozen([
            self.item("DS-01", {"wiki/index.md": "index"}),
            self.item("DS-02", {"wiki/log.md": "rotate", "wiki/log-sealed-2026-10-01.md": "rotate"},
                      rotate_before="2026-10-01"),
            self.item("DS-03", {"wiki/log.md": "append"})])
        approval = self.approve(proposal, ["DS-01", "DS-02", "DS-03"])
        report = sleep.apply(self.root, proposal, approval, ["DS-01", "DS-02", "DS-03"], os.environ["WIKI_SCRIPTS"])
        self.assertEqual(report[1]["written"], ["wiki/log.md", "wiki/log-sealed-2026-10-01.md"])
        self.assertIn("now historical", (self.root / "wiki/index.md").read_text(encoding="utf-8"))
        result = sleep.compare(before, self.snapshot(), ["wiki/index.md", "wiki/log.md", "wiki/log-sealed-2026-10-01.md"])
        self.assertEqual((result["unexpected"], result["lost_log_entries"], result["bad_seals"]), ([], {}, []))
        self.assertIn("maintenance | 3 approved", (self.root / "wiki/log.md").read_text(encoding="utf-8"))

    def test_vanished_reports_lines_lost_on_a_branch_and_native_items_stay_manual(self):
        def git(*args):
            subprocess.run(["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t@t", *args],
                           check=True, capture_output=True)
        git("init", "-q", "-b", "main")
        git("add", "-A")
        git("commit", "-qm", "base")
        git("switch", "-qc", "sleep/2026-11-25")
        a = self.root / "wiki/topic/a.md"
        text = a.read_text(encoding="utf-8")
        old = "## S02 Implementation Checkpoint" + NL + NL + "Old old old old." + NL + NL
        moved = text.replace(old, "") + NL + "## History" + NL + NL + "### S02 Implementation Checkpoint" + NL + NL + "Old old old old." + NL
        a.write_text(moved.replace("Body", "x"), encoding="utf-8", newline=NL)
        (self.root / "wiki/topic/c.md").write_text("# C" + NL, encoding="utf-8", newline=NL)
        git("commit", "-qam", "sleep")
        result = sleep.vanished(self.root, "main", "sleep/2026-11-25")
        self.assertEqual(result["vanished_lines"], {"wiki/topic/a.md": ["## S02 Implementation Checkpoint"],
                                                    "wiki/topic/c.md": ["> Updated: 2026-10-01", "Nobody links here."]})
        item = self.item("DS-01", {"graphify-out/": "native"}, command="graphify update .")
        proposal = self.frozen([item])
        report = sleep.apply(self.root, proposal, self.approve(proposal, ["DS-01"]), ["DS-01"])
        self.assertEqual(report[0]["run_yourself"], ["graphify update ."])
        with self.assertRaises(ValueError):
            sleep.freeze(self.root, self.run_dir, {"items": [self.item("DS-02", {"wiki/": "native"}, command="x")]})
        removal = self.frozen([self.item("DS-03", {"wiki/topic/c.md": "remove"})])
        sleep.apply(self.root, removal, self.approve(removal, ["DS-03"]), ["DS-03"])
        self.assertFalse((self.root / "wiki/topic/c.md").exists())
        for protected in ("wiki/log.md", "wiki/index.md", "raw/t/source.md"):
            with self.assertRaises(ValueError):
                sleep.freeze(self.root, self.run_dir, {"items": [self.item("DS-04", {protected: "remove"})]})

    def test_cli_init_scan_show_and_logview(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        run = subprocess.run([sys.executable, "-B", str(SCRIPT), "init", "--root", str(self.root), "--as-of", "2026-11-25"],
                             capture_output=True, text=True, check=True).stdout.strip()
        self.assertIn(str(Path(".git") / "deep-sleep"), run)
        out = Path(run) / "before.json"
        subprocess.run([sys.executable, "-B", str(SCRIPT), "scan", "--root", str(self.root), "--as-of", "2026-11-25",
                        "--out", str(out)], capture_output=True, check=True)
        refused = subprocess.run([sys.executable, "-B", str(SCRIPT), "scan", "--root", str(self.root), "--as-of",
                                  "2026-11-25", "--out", str(out)], capture_output=True)
        self.assertNotEqual(refused.returncode, 0)
        shown = subprocess.run([sys.executable, "-B", str(SCRIPT), "show", "--snapshot", str(out), "--section", "stale"],
                               capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(shown)["total"], 1)
        view = subprocess.run([sys.executable, "-B", str(SCRIPT), "logview", "--root", str(self.root), "--log",
                               "wiki/log.md", "--since", "2026-11-01"], capture_output=True, text=True, check=True).stdout
        self.assertIn("Delivered B", view)
        self.assertNotIn("Legacy", view)


if __name__ == "__main__":
    unittest.main()
