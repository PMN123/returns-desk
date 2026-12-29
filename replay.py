"""Compare reminder policies on fictional library records without sending messages."""

from itertools import product
import json
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent
WAITS = (0, 5, 15, 30, 60, 90)
LAGS = (0, 4, 12, 30, 90)


class Update(NamedTuple):
    revision: int
    at: int
    received: int
    state: str


def decide(visible):
    """Policies only see received snapshots, in delivery order. Count proposed sends."""
    if not visible:
        return (0, 0, 0)
    return (
        sum(x.state == "due" for x in visible),
        int(visible[-1].state == "due"),
        int(max(visible, key=lambda x: x.revision).state == "due"),
    )


def visible_at(deliveries, wait):
    # The job concerns the fixed cutoff. A grace period changes knowledge, not the target.
    return sorted((x for x in deliveries if x.at <= 0 and x.received <= wait),
                  key=lambda x: x.received)


def truth(deliveries):
    """Reconstruct the complete source record separately for scoring. Reject bad inputs."""
    revisions = {}
    for x in deliveries:
        if any(type(i) is not int for i in x[:3]) or x.at > 0 or x.received < x.at:
            raise ValueError("invalid clock")
        if x.state not in {"due", "renewed", "returned"}:
            raise ValueError("unknown status")
        event = (x.at, x.state)
        if revisions.setdefault(x.revision, event) != event:
            raise ValueError("conflicting copy")
    if not revisions or sorted(revisions) != list(range(1, len(revisions) + 1)):
        raise ValueError("incomplete source history")
    source = [revisions[i] for i in sorted(revisions)]
    if source[0][1] != "due" or any(a[0] > b[0] or a[1] == "returned"
                                     for a, b in zip(source, source[1:])):
        raise ValueError("invalid lifecycle")
    return int(source[-1][1] == "due")


def grid():
    """Exhaustive stress cases, no random sampling and no frequency assumptions."""
    for changes in ((), ((-3, "renewed"),), ((-3, "returned"),),
                    ((-12, "renewed"), (-3, "returned"))):
        history = ((-45, "due"),) + changes
        for delays in product(LAGS, repeat=len(history)):
            base = [Update(i, at, at + lag, state)
                    for i, ((at, state), lag) in enumerate(zip(history, delays), 1)]
            # Each snapshot is a full state. Repeat only the first message, after receipt.
            yield base
            yield base + [base[0]._replace(received=base[0].received + 44)]


def score(traces, wait):
    metrics = [dict(wrong=0, extra=0, missed=0, sent=0, exact=0) for _ in range(3)]
    due = 0
    for trace in traces:
        want = truth(trace)
        due += want
        proposed = decide(visible_at(trace, wait))
        for row, n in zip(metrics, proposed):
            row["wrong"] += n if not want else 0
            row["extra"] += max(0, n - 1) if want else 0
            row["missed"] += int(want and not n)
            row["sent"] += n
            row["exact"] += int(want == n)
    return dict(wait=wait, due=due, total=len(traces), results=metrics)


def cases():
    for item in json.loads((ROOT / "cases.json").read_text()):
        trace = [Update(*x) for x in item["deliveries"]]
        assert [truth(trace), *decide(visible_at(trace, 0))] == item["expected"], item["title"]
        yield {**item, "counts": [decide(visible_at(trace, w)) for w in WAITS]}


def render():
    traces = list(grid())
    data = dict(scores=[score(traces, w) for w in WAITS], examples=list(cases()))
    template = (ROOT / "workbook.html.in").read_text()
    assert template.count("@@DATA@@") == 1
    return template.replace("@@DATA@@", json.dumps(data, ensure_ascii=True).replace("<", r"\u003c"))


if __name__ == "__main__":
    (ROOT / "index.html").write_text(render())
    print("Rebuilt index.html from the local synthetic cases.")
