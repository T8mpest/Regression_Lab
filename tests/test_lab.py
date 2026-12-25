import json
import unittest
from unittest.mock import patch
import benchmark as b
import live


class LabTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = [r for i, s in enumerate(b.read_scenarios()) for r in b.build(i, s)]
        for r in cls.rows:
            r["scores"] = b.scores(r["reference"], r["candidate"])
        cls.dev = [r for r in cls.rows if r["split"] == "dev"]
        cls.test = [r for r in cls.rows if r["split"] == "test"]

    def test_split(self):
        self.assertEqual((len(self.dev), len(self.test)), (144, 288))
        self.assertFalse({r["transcript"] for r in self.dev} & {r["transcript"] for r in self.test})
        self.assertEqual(len(set(r["transcript"] for r in self.rows)), 36)

    def test_design(self):
        for i in range(0, len(self.rows), 12):
            group = self.rows[i:i+12]
            self.assertEqual(sum(r["defect"] for r in group), 8)
            self.assertEqual(len({json.dumps(r["candidate"]) for r in group}), 12)

    def test_no_test_tuning(self):
        with self.assertRaises(ValueError):
            b.calibrate(self.test, "lexical")

    def test_token_frequencies(self):
        self.assertAlmostEqual(b.jaccard(b.words("A a b"), b.words("a b")), 2/3)

    def test_equal_threshold_is_accepted(self):
        rows = [{"scores": {"m": .5}, "defect": x} for x in [True, False]]
        self.assertEqual(b.evaluate(rows, "m", .5)["fp"], 0)

    def test_owner_exchange_is_invisible_to_bag(self):
        for r in self.test:
            if r["variant"] == "swap":
                self.assertEqual(r["scores"]["lexical"], 1)
                self.assertEqual(r["scores"]["fields"], 0)

    def test_reordering(self):
        for r in self.test:
            if r["variant"] == "reorder":
                self.assertEqual(r["scores"]["hybrid"], 1)
                self.assertEqual(r["scores"]["exact"], 0)

    def test_duplicate_keys(self):
        bad = self.test[0]["reference"][:1] * 2
        with self.assertRaises(ValueError):
            b.scores(bad, bad)

    def test_snapshot(self):
        for method, expected in zip(b.METHODS, [(192,72), (161,24), (120,0), (168,0)]):
            t = b.calibrate(self.dev, method)
            m = b.evaluate(self.test, method, t)
            self.assertEqual((m["tp"], m["fp"]), expected)

    def test_judge_input(self):
        r = self.dev[0]
        msg = live.judge_payload("demo", r["reference"], r["candidate"])["messages"][-1]
        self.assertEqual(set(json.loads(msg["content"])), {"reference", "candidate"})

    def test_cosine(self):
        self.assertAlmostEqual(live.cosine([1,0], [1,1]), 2 ** -.5)

    @patch("live.post", side_effect=AssertionError)
    def test_no_accidental_calls(self, mock):
        with patch("sys.argv", ["live.py", "--mode", "judge", "--model", "demo"]):
            live.main()
        mock.assert_not_called()

    def test_selected_thresholds(self):
        self.assertEqual(b.calibrate(self.dev, "lexical"), 0.90)
        self.assertEqual(b.calibrate(self.dev, "hybrid"), 0.0)

    def test_threshold_tie_prefers_fewer_false_alarms_then_lower_cutoff(self):
        # Both zero and one score 0.5. Only zero avoids a false alarm.
        flat = [dict(split="dev", defect=flag, scores={"x": 0.5}) for flag in (True, False)]
        self.assertEqual(b.calibrate(flat, "x"), 0.0)
        flat[0]["scores"]["x"] = 0.3
        self.assertEqual(b.calibrate(flat, "x"), 0.35)

    def test_metrics_differentiate_detection_and_balanced_accuracy(self):
        result = b.metrics([(True, True)] * 7 + [(True, False)] + [(False, False)] * 4)
        self.assertEqual(result["recall"], 0.875)
        self.assertEqual(result["balanced_accuracy"], 0.9375)
        with self.assertRaises(ValueError):
            b.metrics([(True, False)])

    def test_all_hybrid_misses_reverse_intent(self):
        cutoff = b.calibrate(self.dev, "hybrid")
        missed = [r for r in self.test if r["defect"] and r["scores"]["hybrid"] >= cutoff]
        self.assertEqual(len(missed), 24)
        self.assertEqual({r["variant"] for r in missed}, {"opposite"})

    def test_negation_and_digits_are_hard_failures(self):
        for r in self.test:
            if r["variant"] in {"quantity", "negation"}:
                self.assertEqual(r["scores"]["fields"], 1)
                self.assertLess(r["scores"]["hybrid"], 0)

    def test_paired_estimate(self):
        cuts = {m: b.calibrate(self.dev, m) for m in b.METHODS}
        result = b.paired(self.test, cuts)["lexical"]
        self.assertAlmostEqual(result["delta"], 0.14322916666666666)
        self.assertEqual((result["lo"], result["hi"]), (0.125, 0.171875))

    def test_invalid_vectors_are_rejected(self):
        for x in ([], [0, 0], [1, float("nan")]):
            with self.assertRaises(ValueError):
                live.cosine(x, [1, 0])

    def test_optional_provider(self):
        self.assertEqual(live.provider_url("https://example.org/v1/", "embeddings"),
                         "https://example.org/v1/embeddings")
        for invalid in ("http://example.org", "https://user@example.org", "file:///tmp"):
            with self.assertRaises(ValueError):
                live.provider_url(invalid, "embeddings")


class ViewerTests(unittest.TestCase):
    def test_decisions_match_summary(self):
        import demo
        records = demo.load_records()
        self.assertEqual(len(records), 24)
        self.assertEqual(sum(map(len, records.values())), 288)
        stats = {r["method"]: r for r in demo.read("metrics.csv")}
        for i, method in enumerate(b.METHODS):
            counts = b.metrics((v[2], bool(v[3][i])) for group in records.values() for v in group)
            for k, value in counts.items():
                self.assertAlmostEqual(value, float(stats[method][k]))

    def test_documented_example(self):
        import demo
        group = demo.load_records()["M13"]
        indices = list(demo.VARIANTS)
        for variant, expected in (("opposite", [1, 1, 0, 0]),
                                  ("swap", [1, 0, 1, 1]), ("free", [1, 1, 0, 0])):
            self.assertEqual(group[indices.index(variant)][3], expected)


class PilotTests(unittest.TestCase):
    def test_pilot_rejections(self):
        from score_pilot import evaluate
        rows = evaluate()
        self.assertEqual(len(rows), 48)
        for style, expected in (("literal", [1, 1, 1, 1]), ("paraphrase", [24, 24, 1, 1])):
            batch = [r for r in rows if r["style"] == style]
            self.assertEqual(len(batch), 24)
            self.assertEqual([sum(r[m] for r in batch) for m in b.METHODS], expected)
            self.assertEqual([r["meeting"] for r in batch if r["hybrid"]], ["M35"])

    def test_pilot_keeps_the_repeated_date_discrepancy(self):
        from score_pilot import PILOT, read_rows
        examples = read_rows(PILOT / "lists.tsv", "\t")
        seen = [r["due2"] for r in examples if r["meeting"] == "M35"]
        self.assertEqual(seen, ["2027-02-09", "2027-02-09"])
        ref = next(b.build(34, b.read_scenarios()[34]))["reference"]
        self.assertEqual(ref[1]["due"], "2027-02-11")
