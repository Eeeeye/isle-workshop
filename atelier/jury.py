"""Anonymous offline score sheets. No award, registration or permission is issued."""

import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parents[1]
RULES = json.loads((ROOT / "config/jury.json").read_text(encoding="utf-8"))
SAMPLE = ROOT / "config/jury-example.csv"


def read_sheet(source):
    with source.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        header = ["entry", "track", "judge", "recused", *RULES["flags"], *RULES["weights"]]
        if reader.fieldnames != header:
            raise ValueError("请使用样表中的列名和次序")
        return list(reader)


def rank(entries):
    weights = RULES["weights"]
    if (
        set(weights) != set(RULES["criteria"])
        or sum(weights.values()) != 100
        or not all(type(w) is int and w > 0 for w in weights.values())
    ):
        raise ValueError("评审维度和正整数权重之和须核准")
    if not entries:
        raise ValueError("没有评分行")
    votes = defaultdict(dict)
    settings = {}
    for i, row in enumerate(entries, start=2):
        eid = row["entry"]
        judge = row["judge"]
        track = row["track"]
        flags = tuple(row[k] for k in RULES["flags"])
        if (
            None in row
            or None in row.values()
            or not re.fullmatch(r"C-[0-9]{2,6}", eid)
            or not re.fullmatch(r"R[1-9][0-9]{0,2}", judge)
            or track not in RULES["tracks"]
            or judge in votes[eid]
            or not set((*flags, row["recused"])) <= {"0", "1"}
            or settings.setdefault(eid, (track, flags)) != (track, flags)
        ):
            raise ValueError(f"第 {i} 行的编号、赛道、资格或评委记录错误")
        marks = [row[k] for k in weights]
        if row["recused"] == "1":
            if any(marks):
                raise ValueError(f"第 {i} 行回避后不得打分")
            votes[eid][judge] = None
        else:
            if not all(re.fullmatch(r"0|[1-9][0-9]?|100", v) for v in marks):
                raise ValueError(f"第 {i} 行各项应填 0 至 100 的整数")
            votes[eid][judge] = {k: int(row[k]) for k in weights}
    results = []
    for eid, (track, flags) in sorted(settings.items()):
        clean = [v for v in votes[eid].values() if v]
        suspended = [
            name for name, bit in zip(RULES["flags"].values(), flags, strict=True) if bit == "0"
        ]
        medians = {}
        if len(clean) < 3:
            suspended.append("补足三位独立评委")
        if not suspended:
            medians = {k: median([v[k] for v in clean]) for k in weights}
        score = sum(weights[k] * v for k, v in medians.items()) / 100 if medians else None
        if score is not None and score < RULES["threshold"]:
            suspended.append("未达到试样分数线")
        results.append(
            dict(
                entry=eid,
                track=track,
                valid=len(clean),
                recused=len(votes[eid]) - len(clean),
                median=medians,
                points=score,
                hold=suspended,
                next_step="暂缓" if suspended else "候补",
            )
        )
    for track in RULES["tracks"]:
        pool = [x for x in results if x["track"] == track and not x["hold"]]

        def order(r):
            return r["points"], r["median"]["craft"], r["median"]["story"]

        if pool:
            first = max(map(order, pool))
            leads = [r for r in pool if order(r) == first]
            for r in leads:
                r["next_step"] = "同分复议" if len(leads) > 1 else "试样候选"
    return results
