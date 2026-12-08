"""Synthetic fixtures only; never writes to the real creative case or corpus."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import Pipeline, WorkflowError, digest, write_json, read_json


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.case = self.root / "cases" / "test"
        self.case.mkdir(parents=True)
        self.engine = Pipeline(self.root)
        self.doc = self.case / "concept.md"
        self.doc.write_text("测试概念：一封信。\n", encoding="utf-8")
        (self.case / "draft.md").write_text("测试草稿输入。", encoding="utf-8")
        write_json(self.case / "case.json", {"delivery_root": str(self.root / "delivery"), "stages": [{"id": "concept", "document": "concept.md", "allowed_artifacts": ["concept_brief"]}, {"id": "draft", "document": "draft.md", "allowed_artifacts": ["script"]}]})
        self.task = {"title": "隔离测试", "stage": "concept", "artifact_type": "concept_brief", "scope": "仅合成内容", "instructions": "写一行测试。", "inputs": ["concept.md"], "sample_ids": [], "blocking_questions": [], "output_status": "draft"}
        write_json(self.case / "task.json", self.task)
        self.before = self.case / "before.md"
        self.after = self.case / "after.md"
        self.before.write_text("旧稿甲。\n", encoding="utf-8")
        self.after.write_text("新稿乙。\n", encoding="utf-8")
        self.evidence = self.case / "evidence.txt"
        self.evidence.write_text("合成测试用户：这个版本采用。", encoding="utf-8")
        self.feedback = {"actor": "user", "acceptance": "accepted", "acceptance_scope": "whole_output", "quote": "这个版本采用。", "evidence_path": str(self.evidence), "observed_change": "测试变化", "interpretation": "测试推断", "applicability": "仅测试", "generation_action": "仅测试动作", "do_not_generalize_as": "不能作为真实偏好", "before_excerpt": "旧稿甲。", "after_excerpt": "新稿乙。"}

    def tearDown(self):
        self.temp.cleanup()

    def start(self):
        return self.engine.prepare("test", "task.json")["run"]

    def captured(self):
        rid = self.start()
        self.engine.capture("test", rid, self.before, "v1")
        self.engine.capture("test", rid, self.after, "v2")
        return rid

    def reviewed(self, feedback=None):
        rid = self.captured()
        write_json(self.case / "feedback.json", feedback or self.feedback)
        review = self.engine.review("test", rid, "v1", "v2", self.case / "feedback.json")["review"]
        return rid, review

    def test_roundtrip_harvest_retrieve_and_deliver(self):
        rid, review = self.reviewed()
        sample = self.engine.harvest("test", rid, review)["sample"]
        self.assertEqual(self.engine.harvest("test", rid, review)["status"], "already_harvested")
        task2 = dict(self.task, sample_ids=[sample])
        write_json(self.case / "task2.json", task2)
        run2 = self.engine.prepare("test", "task2.json")["run"]
        context = (self.engine.run("test", run2) / "context.md").read_text(encoding="utf-8")
        self.assertIn("测试推断", context)
        output = self.engine.deliver("test", rid, "v2", review, "final.md")
        self.assertEqual(Path(output["destination"]).read_bytes(), self.after.read_bytes())
        self.assertEqual(self.engine.verify("test", rid)["verified_deliveries"], 1)
        with self.assertRaises(WorkflowError):
            self.engine.deliver("test", rid, "v2", review, "final.md")

    def test_no_overwrite_of_output(self):
        rid = self.captured()
        with self.assertRaises(WorkflowError):
            self.engine.capture("test", rid, self.after, "v1")
        self.assertEqual((self.engine.run("test", rid) / "outputs/v1/text.md").read_bytes(), self.before.read_bytes())

    def test_missing_question_blocks_prepare(self):
        task = dict(self.task, blocking_questions=["未决定本次范围"])
        write_json(self.case / "blocked.json", task)
        with self.assertRaises(WorkflowError):
            self.engine.prepare("test", "blocked.json")
        self.assertFalse((self.case / "runs").exists())

    def test_reference_is_bounded_and_pinned_to_source_version(self):
        source = self.root / "reference.docx"

        def write_word(paragraphs):
            with ZipFile(source, "w") as archive:
                archive.writestr(
                    "word/document.xml",
                    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                    "<w:body>" + "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
                    + "</w:body></w:document>",
                )

        write_word(["目标场景", "同一场景的对话", "无关材料" * 3_000])
        write_json(self.root / "material-sources.json", {"test": {"path": source.name, "kind": "合成测试材料"}})
        lookup = self.engine.find_material("test", "目标")
        self.assertEqual(lookup["matches"], [{"position": 1, "preview": "目标场景"}])
        ref = {"source": "test", "start": 1, "end": 2, "source_sha256": lookup["source_sha256"]}
        task_path = self.case / "reference-task.json"
        write_json(task_path, dict(self.task, references=[ref]))
        prepared = self.engine.prepare("test", task_path)
        content = Path(prepared["context"]).read_text(encoding="utf-8")
        self.assertIn("目标场景\n同一场景的对话", content)
        self.assertNotIn("无关材料", content)
        self.assertEqual(len(content), prepared["context_chars"])
        self.engine.verify("test", prepared["run"])
        with self.assertRaisesRegex(ValueError, "超过单段"):
            self.engine.read_material("test", 1, 3, lookup["source_sha256"])
        write_word(["不同版本"])
        with self.assertRaisesRegex(WorkflowError, "素材版本已变化"):
            self.engine.prepare("test", task_path)
        self.assertEqual([p.name for p in (self.case / "runs").iterdir()], [prepared["run"]])

    def test_large_context_package_is_rejected_without_a_run(self):
        big = self.case / "knowledge.md"
        big.write_text("这是额外资料。" * 2_000, encoding="utf-8")
        write_json(self.case / "large.json", dict(self.task, inputs=["concept.md", big.name]))
        with self.assertRaisesRegex(WorkflowError, "超过 10,000 字符"):
            self.engine.prepare("test", "large.json")
        self.assertEqual(list((self.case / "runs").iterdir()), [])

    def test_reference_is_bounded_and_pinned_to_source_version(self):
        source = self.root / "reference.docx"

        def write_word(paragraphs):
            with ZipFile(source, "w") as archive:
                archive.writestr(
                    "word/document.xml",
                    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
                    "<w:body>" + "".join(f"<w:p><w:r><w:t>{p}</w:t></w:r></w:p>" for p in paragraphs)
                    + "</w:body></w:document>",
                )

        write_word(["目标场景", "同一场景的对话", "无关材料" * 3_000])
        write_json(self.root / "material-sources.json", {"test": {"path": source.name, "kind": "合成测试材料"}})
        lookup = self.engine.find_material("test", "目标")
        self.assertEqual(lookup["matches"], [{"position": 1, "preview": "目标场景"}])
        ref = {"source": "test", "start": 1, "end": 2, "source_sha256": lookup["source_sha256"]}
        task_path = self.case / "reference-task.json"
        write_json(task_path, dict(self.task, references=[ref]))
        prepared = self.engine.prepare("test", task_path)
        content = Path(prepared["context"]).read_text(encoding="utf-8")
        self.assertIn("目标场景\n同一场景的对话", content)
        self.assertNotIn("无关材料", content)
        self.assertEqual(len(content), prepared["context_chars"])
        self.engine.verify("test", prepared["run"])
        with self.assertRaisesRegex(ValueError, "超过单段"):
            self.engine.read_material("test", 1, 3, lookup["source_sha256"])
        write_word(["不同版本"])
        with self.assertRaisesRegex(WorkflowError, "素材版本已变化"):
            self.engine.prepare("test", task_path)
        self.assertEqual([p.name for p in (self.case / "runs").iterdir()], [prepared["run"]])

    def test_large_context_package_is_rejected_without_a_run(self):
        big = self.case / "knowledge.md"
        big.write_text("这是额外资料。" * 2_000, encoding="utf-8")
        write_json(self.case / "large.json", dict(self.task, inputs=["concept.md", big.name]))
        with self.assertRaisesRegex(WorkflowError, "超过 10,000 字符"):
            self.engine.prepare("test", "large.json")
        self.assertEqual(list((self.case / "runs").iterdir()), [])

    def test_ai_cannot_approve_or_enter_user_corpus(self):
        feedback = dict(self.feedback, actor="ai", acceptance="pending", acceptance_scope="none")
        rid, review = self.reviewed(feedback)
        with self.assertRaises(WorkflowError):
            self.engine.harvest("test", rid, review)
        with self.assertRaises(WorkflowError):
            self.engine.deliver("test", rid, "v2", review, "final.md")
        bad = dict(feedback, acceptance="accepted")
        write_json(self.case / "bad.json", bad)
        with self.assertRaises(WorkflowError):
            self.engine.review("test", rid, "v1", "v2", self.case / "bad.json")

    def test_excerpt_approval_does_not_approve_whole_output(self):
        rid, review = self.reviewed(dict(self.feedback, acceptance_scope="excerpt"))
        with self.assertRaises(WorkflowError):
            self.engine.deliver("test", rid, "v2", review, "final.md")
        sample = self.engine.harvest("test", rid, review)["sample"]
        self.assertEqual(self.engine.samples()[sample]["acceptance_scope"], "excerpt")

    def test_excerpt_review_requires_exact_boundaries(self):
        rid = self.captured()
        feedback = dict(self.feedback, acceptance_scope="excerpt")
        feedback.pop("after_excerpt")
        write_json(self.case / "unbounded.json", feedback)
        with self.assertRaises(WorkflowError):
            self.engine.review("test", rid, "v1", "v2", self.case / "unbounded.json")

    def test_quote_and_excerpt_must_match(self):
        rid = self.captured()
        for key, bad in (("quote", "不存在的作者原话"), ("after_excerpt", "并不存在的修改")):
            file = self.case / (key + ".json")
            write_json(file, dict(self.feedback, **{key: bad}))
            with self.assertRaises(WorkflowError):
                self.engine.review("test", rid, "v1", "v2", file)

    def test_metadata_tampering_rejected(self):
        rid, review = self.reviewed(dict(self.feedback, actor="ai", acceptance="pending", acceptance_scope="none"))
        path = self.engine.run("test", rid) / "reviews" / review / "record.json"
        record = read_json(path)
        record.update(actor="user", acceptance="accepted", acceptance_scope="whole_output")
        path.write_text(json.dumps(record), encoding="utf-8")
        for action in (lambda: self.engine.verify("test", rid), lambda: self.engine.harvest("test", rid, review), lambda: self.engine.deliver("test", rid, "v2", review, "final.md")):
            with self.assertRaises(WorkflowError):
                action()

    def test_content_tampering_rejected(self):
        rid = self.captured()
        (self.engine.run("test", rid) / "outputs/v1/text.md").write_text("被覆盖", encoding="utf-8")
        with self.assertRaises(WorkflowError):
            self.engine.verify("test", rid)

    def test_path_escape_rejected(self):
        with self.assertRaises(WorkflowError):
            self.engine.prepare("../escape", "task.json")
        rid, review = self.reviewed()
        with self.assertRaises(WorkflowError):
            self.engine.deliver("test", rid, "v2", review, "../outside.md")

    def test_delivery_drift_rejected(self):
        rid, review = self.reviewed()
        output = self.engine.deliver("test", rid, "v2", review, "final.md")
        Path(output["destination"]).write_text("已变化", encoding="utf-8")
        with self.assertRaises(WorkflowError):
            self.engine.verify("test", rid)

    def test_stage_gate_and_input_change_invalidation(self):
        task = dict(self.task, stage="draft", artifact_type="script", inputs=["draft.md"])
        write_json(self.case / "later.json", task)
        with self.assertRaises(WorkflowError):
            self.engine.prepare("test", "later.json")
        decision = {"actor": "user", "acceptance": "accepted", "stage": "concept", "quote": "这个版本采用。", "evidence_path": str(self.evidence), "document_sha256": digest(self.doc.read_bytes())}
        write_json(self.case / "decision.json", decision)
        self.engine.accept_stage("test", "concept", self.case / "decision.json")
        self.assertEqual(self.engine.stages("test")[0]["status"], "accepted")
        self.engine.prepare("test", "later.json")
        self.doc.write_text("概念被人工修改", encoding="utf-8")
        self.assertEqual(self.engine.stages("test")[0]["status"], "needs_review")
        with self.assertRaises(WorkflowError):
            self.engine.prepare("test", "later.json")

    def test_stage_document_must_be_in_context(self):
        write_json(self.case / "wrong.json", dict(self.task, inputs=["draft.md"]))
        with self.assertRaises(WorkflowError):
            self.engine.prepare("test", "wrong.json")

    def test_wrong_artifact_cannot_bypass_stage(self):
        write_json(self.case / "wrong-artifact.json", dict(self.task, artifact_type="script"))
        with self.assertRaises(WorkflowError):
            self.engine.prepare("test", "wrong-artifact.json")

    def test_existing_run_cannot_continue_after_input_change(self):
        rid, review = self.reviewed()
        self.doc.write_text("输入已变化", encoding="utf-8")
        self.engine.verify("test", rid)  # Historical evidence is still intact.
        with self.assertRaises(WorkflowError):
            self.engine.capture("test", rid, self.after, "v3")
        with self.assertRaises(WorkflowError):
            self.engine.deliver("test", rid, "v2", review, "final.md")


if __name__ == "__main__":
    unittest.main(verbosity=2)
