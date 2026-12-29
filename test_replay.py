"""Offline checks for the fictional circulation desk."""

import json
import unittest
from itertools import permutations

from replay import ROOT, WAITS, Update, cases, decide, grid, render, score, truth, visible_at


class ReplayTests(unittest.TestCase):
    def test_manual_examples(self):
        examples = list(cases())
        self.assertEqual(len(examples), 7)
        for case in examples:
            with self.subTest(title=case["title"]):
                trace = [Update(*d) for d in case["deliveries"]]
                self.assertEqual([truth(trace), *decide(visible_at(trace, 0))], case["expected"])

    def test_clock_boundary_and_no_lookahead(self):
        due = Update(1, -20, -10, "due")
        returned = Update(2, -1, 5, "returned")
        self.assertEqual(visible_at([due, returned], 4), [due])
        self.assertEqual(decide(visible_at([due, returned], 5)), (1, 0, 0))
        self.assertEqual(visible_at([due, Update(2, 1, 2, "renewed")], 5), [due])

    def test_conflict_and_impossible_history(self):
        due = Update(1, -12, -10, "due")
        back = Update(2, -3, 10, "returned")
        for trace in ([], [due, due._replace(state="renewed")], [back],
                      [due, back._replace(received=-4)], [due, back._replace(revision=3)],
                      [due, back, Update(3, -1, 0, "due")], [due._replace(state="unknown")]):
            with self.assertRaises(ValueError):
                truth(trace)

    def test_delivery_sequence_and_duplicate_invariance(self):
        due = Update(1, -30, 0, "due")
        renewed = Update(2, -10, 0, "renewed")
        back = Update(3, -2, 0, "returned")
        for trace in permutations([due, renewed, back, due]):
            self.assertEqual(decide(visible_at(trace, 0))[2], 0)

    def test_more_time_can_introduce_error(self):
        trace = [Update(1, -45, 45, "due"), Update(2, -3, 87, "returned")]
        self.assertEqual([decide(visible_at(trace, w))[2] for w in (30, 60, 90)], [0, 1, 0])

    def test_grid_against_independent_oracle(self):
        # Within this narrow exercise a renewal or return always cancels this reminder.
        traces = list(grid())
        self.assertEqual(len(set(map(tuple, traces))), 2 * (5 + 25 + 25 + 125))
        for trace in traces:
            expected = int(all(x.state == "due" for x in trace))
            self.assertEqual(truth(trace), expected)
            for wait in WAITS:
                seen = [x.state for x in trace if x.received <= wait]
                self.assertEqual(decide(visible_at(trace, wait))[2],
                                 int(bool(seen) and set(seen) == {"due"}))
            self.assertEqual(decide(visible_at(trace, 90))[2], expected)

    def test_accounting(self):
        for wait in WAITS:
            s = score(list(grid()), wait)
            self.assertEqual(s["due"], 10)
            for m in s["results"]:
                self.assertEqual(m["sent"], m["wrong"] + m["extra"] + s["due"] - m["missed"])
            for m in s["results"][1:]:
                self.assertEqual(m["exact"], s["total"] - m["wrong"] - m["missed"])

    def test_saved_output(self):
        html = render()
        self.assertEqual((ROOT / "index.html").read_text(), html)
        data = json.loads(html.split('id="data">', 1)[1].split("</script>", 1)[0])
        self.assertEqual(data["scores"][0], score(list(grid()), 0))
        self.assertEqual(data["examples"], json.loads(json.dumps(list(cases()))))
        self.assertNotIn("@@DATA@@", html)
        for fragment in ("https:", "http:", "fetch(", "WebSocket(", "sendBeacon("):
            self.assertNotIn(fragment, html)


if __name__ == "__main__":
    unittest.main()
