"""All inputs here are fabricated metadata, including records labelled as real."""
from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from jah import ROOT, assurance
from jah.cli import main
from jah.contracts import MAX, canonical, digest, load, publish
from jah.qc import audit, batch, brief, read_views, view_batch


def fixture():
    return load(ROOT / "examples/qc.json")


def sample(**values):
    return fixture()["episodes"][0] | values


def request(*rows):
    spec = fixture()["standard"]
    spec["sources"] = {r["id"]: r["sha256"] for r in rows}
    return dict(standard=spec, digest=digest(spec), episodes=list(rows), context="dev")


def cameras(*rows):
    spec = fixture()["standard"]
    del spec["sources"]
    standard = dict(sources={r["id"]: r["sha256"] for r in rows},
                    partitions={r["id"]: dict(group=r["group"], split=r["split"]) for r in rows},
                    views={"top": spec, "wrist": spec})
    records = [dict(view=name, episode=deepcopy(r)) for name in standard["views"] for r in rows]
    return dict(standard=standard, digest=digest(standard), context="dev"), records


def call(code, *args):
    out = io.StringIO()
    with redirect_stdout(out), redirect_stderr(io.StringIO()):
        actual = main(list(map(str, args)))
    if actual != code:
        raise AssertionError((actual, out.getvalue()))
    return out.getvalue()


class Report(unittest.TestCase):
    def test_mixed_and_missing_evidence(self):
        a = sample(complete=False, sample_review="unverified", action="requested")
        b = sample(id="b", sha256="b"*64, sample_review="fail", calibration="wrong")
        c = sample(id="c", sha256="c"*64, calibration=None)
        del c["sample_review"], c["complete"]
        data = request(a, b, c, sample(id="d", sha256="d"*64))
        before = deepcopy(data)
        result = batch(data)
        self.assertEqual(data, before)
        first, second, third, fourth = result["episodes"]
        self.assertEqual(first["failures"], ["incomplete"])
        self.assertEqual(first["unverified"], ["unverified-review", "unconfirmed-action"])
        self.assertEqual(first["action"], "unknown")
        self.assertEqual(second["failures"], ["review-failed", "calibration"])
        self.assertEqual(second["unverified"], [])
        self.assertEqual(third["quality"], "UNVERIFIED")
        self.assertEqual(third["unverified"], ["unverified-completion", "unverified-review",
                                               "unverified-calibration"])
        self.assertEqual(fourth["quality"], "VERIFIED")
        self.assertEqual([result["summary"][k] for k in ("verified", "failed", "unverified", "both")],
                         [1, 2, 2, 1])
        self.assertEqual(result["quarantined"], 3)
        self.assertEqual(result["summary"]["disposition"], "QUARANTINED")
        self.assertEqual(result["manual_review"], result["quarantine"])

    def test_split_and_claims(self):
        for split in ("train", "dev", "validation", "test"):
            data = request(sample(source="real", split=split, media_verified=True, training_authorized=True))
            result = batch(data | dict(media_verified=True, formal_verdict=True, release_authorized=True))
            self.assertEqual(result["status"], "metadata-pass")
            self.assertEqual(result["context"], "dev")
            self.assertEqual(result["episodes"][0]["split"], split)
            self.assertFalse(result["episodes"][0]["eligible_for_training_review"])
            self.assertEqual(result["summary"]["duplicate_content"], "NOT_APPLICABLE")
            self.assertEqual(result["summary"]["media"], "UNVERIFIED")
            for key in ("media_verified", "training_authorized", "formal_verdict", "release_authorized"):
                self.assertIs(result[key], False)
        for row in (sample(split="other"), sample(split="dev", source_split="train"), sample(group=" g")):
            with self.assertRaises(ValueError):
                batch(request(row))

    def test_unsupported_media_and_rights(self):
        data = fixture()
        e = data["episodes"][0]
        e["streams"]["imu"] = e["streams"].pop("rgb")
        spec = data["standard"]
        spec["streams"]["imu"] = spec["streams"].pop("rgb")
        data["digest"] = digest(spec)
        self.assertEqual(batch(data)["summary"]["media"], "NOT_APPLICABLE")
        e["streams"]["extra"] = dict(authorized=False)
        with self.assertRaisesRegex(ValueError, "channel rights"):
            batch(data)

    def test_single_request_no_partial_green(self):
        data = request(sample(), sample(id="b", sha256="b"*64))
        subset = data["episodes"][:1]
        partial = audit(subset, data["standard"], data["digest"])
        self.assertEqual(partial["summary"]["duplicate_content"], "UNVERIFIED")
        self.assertFalse(partial["episodes"][0]["eligible_for_training_review"])
        with self.assertRaisesRegex(ValueError, "incomplete batch"):
            batch(data | dict(episodes=subset))
        with self.assertRaisesRegex(ValueError, "duplicate episode"):
            batch(request(sample(), sample()))

    def test_real_never_exported(self):
        data = fixture()
        data["episodes"][0].update(source="real", split="train")
        with TemporaryDirectory() as tmp:
            dest = Path(tmp, "request")
            with self.assertRaisesRegex(PermissionError, "real data"):
                assurance.prepare(dict(kind="metadata", data=data, standard_pin=None), "author", dest)
            self.assertFalse(dest.exists())


class WholeBatch(unittest.TestCase):
    def test_shipped_fixture_and_domain_refuse_partial_batches(self):
        header = ROOT / "examples/qc-batch.json"
        data = ROOT / "examples/qc-views.jsonl"
        pin = "5286d23b37a4e815b8bf98b80499a4fb9aa8681c6c45d8083fb499e86aa27782"
        report = json.loads(call(4, "qc", "--input", header, "--records", data, "--pin", pin))
        self.assertEqual(report["quarantine"], ["sample-02"])
        self.assertEqual(report["summary"]["failed"], 0)
        self.assertEqual(report["summary"]["unverified"], 1)
        self.assertEqual(report["summary"]["view_records"], 4)
        mixed = request(sample())
        mixed["standard"]["views"] = load(header)["standard"]["views"]
        mixed["digest"] = digest(mixed["standard"])
        with self.assertRaisesRegex(ValueError, "requires --records"):
            batch(mixed)
        with TemporaryDirectory() as tmp:
            path = Path(tmp, "partial")
            partial = request(sample(), sample(id="b", sha256="b"*64))
            partial["episodes"].pop()
            publish(path, partial)
            call(2, "domain", "--kind", "qc", "--input", path)


    def test_conflicts_cross_camera_and_episode_boundaries(self):
        rows = [sample(id="a", split="train"), sample(id="b", split="test"),
                sample(id="c", split="train", sha256="c"*64),
                sample(id="d", split="test", group="other", sha256="d"*64)]
        header, records = cameras(*rows)
        result = view_batch(header, records, header["digest"])
        self.assertEqual(result, view_batch(header, reversed(records), header["digest"]))
        self.assertEqual(result["summary"]["failure_reasons"], {"duplicate-content": 2, "group-leakage": 3})
        self.assertEqual(result["summary"]["group_leakage"], "FAILED")
        self.assertEqual(result["quarantine"], ["a", "b", "c"])
        self.assertEqual(result["episodes"][3]["quality"], "VERIFIED")
        self.assertEqual(result["summary"]["view_records"], 8)
        self.assertEqual(result["summary"]["splits"], {"train": 2, "test": 2})
        self.assertEqual(batch(request(*rows))["quarantine"], result["quarantine"])

    def test_payload_aliases_and_view_diagnostics(self):
        header, records = cameras(sample(id="a"), sample(id="b", group="g", split="test", sha256="b"*64))
        records[-1]["episode"]["streams"]["rgb"]["indices"][0] = False
        clean = view_batch(header, records)
        self.assertEqual(clean["summary"]["duplicate_content"], "VERIFIED")
        self.assertEqual(clean["summary"]["group_leakage"], "VERIFIED")
        self.assertEqual(clean["episodes"][1]["view_issues"], {"wrist": ["rgb.index"]})
        self.assertEqual(clean["quarantine"], ["b"])
        for value in ({"a": "e"*64}, {"a": "e"*64, "b": "bad"}):
            header["standard"]["content_sha256"] = value
            header["digest"] = digest(header["standard"])
            with self.assertRaisesRegex(ValueError, "content digest"):
                view_batch(header, records)
        header["standard"]["content_sha256"] = dict.fromkeys(["a", "b"], "e"*64)
        header["digest"] = digest(header["standard"])
        report = view_batch(header, records)
        self.assertEqual(report["quarantine"], ["a", "b"])
        self.assertEqual(report["summary"]["failure_reasons"]["duplicate-content"], 2)

    def test_manifest_and_missing_or_duplicate_views(self):
        header, records = cameras(sample(), sample(id="b", sha256="b"*64))
        for bad in (records[:-1], records[::2], [], records + records[:1],
                    [records[0] | dict(view="unknown")] + records[1:]):
            with self.assertRaises(ValueError):
                view_batch(header, bad)
        for change in (dict(split="train"), dict(group="other"), dict(sha256="0"*64), dict(authorized=1),
                       dict(source="real"), dict(start=1), dict(length=True)):
            bad = deepcopy(records)
            bad[-1]["episode"].update(change)
            with self.assertRaises(ValueError):
                view_batch(header, bad)
        with self.assertRaisesRegex(ValueError, "pin mismatch"):
            view_batch(header, records, "0"*64)
        header["standard"]["views"]["wrist"]["skew"] = 20
        with self.assertRaisesRegex(ValueError, "standard drift"):
            view_batch(header, records)

    def test_large_batch_bounded_lines_compact_text_and_immutable_receipt(self):
        rows = [sample(id=f"ep_{i:04d}", sha256=f"{i:064x}", source="real", split="train",
                       calibration=None, action="unknown", sample_review="unverified", length=600)
                for i in range(179)]
        for row in rows:
            row["streams"]["rgb"].update(indices=list(range(600)), timestamps=list(range(0, 6000, 10)))
        header, records = cameras(*rows)
        with TemporaryDirectory() as tmp:
            manifest, data, target = (Path(tmp, n) for n in ("header", "views", "out"))
            publish(manifest, header)
            data.write_bytes(b"".join(canonical(r) + b"\n" for r in records))
            self.assertGreater(data.stat().st_size, MAX)
            args = ["qc", "--input", manifest, "--records", data, "--pin", header["digest"], "--out", target]
            text = call(4, *args, "--format", "text")
            report = load(target)
            self.assertEqual(text.strip(), brief(report))
            self.assertLess(len(text.splitlines()), 12)
            self.assertIn("train 179", text)
            self.assertNotIn("ep_0178", text)
            self.assertEqual(report["summary"]["unverified_reasons"]["unverified-review"], 179)
            self.assertEqual(report["summary"]["group_leakage"], "NOT_APPLICABLE")
            self.assertEqual((report["summary"]["failed"], report["quarantined"]), (0, 179))
            self.assertEqual(report["summary"]["view_records"], 358)
            data.write_bytes(canonical(records[0]) + b"\n")
            call(2, *args)
            self.assertEqual(load(target), report)
            call(2, "qc", "--input", manifest)

    def test_invalid_lines_and_linked_input(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp, "rows")
            for invalid in (b'{"x":1,"x":2}', b'{"float":1.1}', b"\n", b" " * MAX + b"{}"):
                path.write_bytes(invalid)
                with self.assertRaises(ValueError):
                    list(read_views(path))
            link = Path(tmp, "link")
            link.symlink_to(path)
            with self.assertRaisesRegex(ValueError, "unsafe"):
                list(read_views(link))

    def test_cli_success_and_no_overwrite(self):
        header, records = cameras(sample())
        with TemporaryDirectory() as tmp:
            manifest, data, target = (Path(tmp, n) for n in ("header", "views", "out"))
            publish(manifest, header)
            data.write_bytes(b"".join(canonical(r) + b"\n" for r in records))
            args = ["qc", "--input", manifest, "--records", data, "--out", target]
            result = json.loads(call(0, *args))
            self.assertEqual(load(target), result)
            self.assertEqual(result["total"], 1)
            self.assertFalse(result["media_verified"])
            call(6, *args)
            self.assertEqual(load(target), result)
