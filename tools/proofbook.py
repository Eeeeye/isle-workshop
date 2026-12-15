"""Rebuild the reviewer's evidence entirely from simulated workshop inputs.

Always run as a command, outside the server. Only a throwaway directory is opened.
No time, random identifiers, contact details or visitor information are exported.
"""

import json
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

from atelier import core
from atelier import workbench as wb
from atelier.crm import Inquiry, Update, capture, metrics, one, update
from atelier.desks import PROFILES, SETTINGS, assist
from atelier.pattern import Idea, select_style
from atelier.show import edition
from atelier.standards import CASES, EQUIPMENT, assess

# Independent, fixed rework instructions for the ten negative controls.
# Do not use the service's proposed correction as the expected input.
FIXES = {
    "J-02": {"wall": 0.68},
    "J-03": {"bezel": 0.34, "stone": 6},
    "J-04": {"line": 0.20, "depth": 0.32},
    "J-07": {"span": 38},
    "J-08": {"prompt": "四瓣莲花，圆弧"},
    "W-02": {"tenon": 3.36},
    "W-03": {"depth": 5.12},
    "W-04": {"line": 0.80, "finish": 0.30},
    "W-07": {"span": 210, "tenon": 6.08},
    "W-08": {"prompt": "四瓣莲花，圆弧"},
}
QUESTIONS = {
    "zh": "打样需要哪些资料？",
    "en": "What should we prepare for a sample?",
    "ja": "試作に必要な資料は何ですか。",
}
# Expected archive values, separately transcribed from the training cards.
DESKS = {
    "jewel": ("JD-08", 8, 150, "首饰打样组"),
    "wood": ("WD-14", 12, 80, "木作试制组"),
    "shoes": ("FT-62", 10, 300, "鞋服开发组"),
    "care": ("HC-03", 7, 200, "日用收纳组"),
    "relief": ("CV-52", 14, 60, "雕刻复样组"),
    "braid": ("BR-26", 9, 100, "编织小样组"),
}


def examine(sample, changes):
    kind = sample["kind"]
    idea = Idea(kind=kind, prompt=changes.get("prompt", sample["prompt"]))
    values = {**sample["measure"], **{k: v for k, v in changes.items() if k != "prompt"}}
    return assess(kind, values, EQUIPMENT[sample["workshop"]], style=select_style(idea))


def pieces():
    assert len(CASES) == len({x["id"] for x in CASES}) == 18
    assert set(FIXES) == {s["id"] for s in CASES if s["expected"]}
    for s in sorted(CASES, key=lambda x: x["id"]):
        before = examine(s, {})
        changes = FIXES.get(s["id"])
        assert before["failed"] == s["expected"] and len(before["checks"]) == 7
        assert before["status"] == ("blocked" if changes else "pending")
        after = examine(s, changes) if changes else before
        assert not after["failed"] and after["status"] == "pending"
        issues = []
        for item, fixed in zip(before["checks"], after["checks"], strict=True):
            assert item["id"] == fixed["id"] and fixed["ok"]
            if not item["ok"]:
                assert item["reason"] and item["change"]
                issues.append(
                    {
                        k: item[k]
                        for k in (
                            "id",
                            "stage",
                            "label",
                            "value",
                            "symbol",
                            "bound",
                            "reason",
                            "change",
                        )
                    }
                    | {"retest": fixed["value"], "retest_bound": fixed["bound"]}
                )
        assert [item["id"] for item in issues] == s["expected"]
        yield {k: s[k] for k in ("id", "title", "prompt", "workshop", "measure", "expected")} | {
            "observed": before["failed"],
            "issues": issues,
            "edit": changes,
            "decision": before["verdict"],
            "after": after["verdict"] if changes else None,
            "spacing": before["checks"][-1]["value"],
        }


def deny(function, code, status):
    try:
        function()
    except core.Problem as exc:
        assert (exc.key, exc.status) == (code, status)
        return exc.status
    raise AssertionError("预期应拒绝此动作")


def run_inquiry(key, lang, q, quantity, batch):
    sku, days, threshold, owner = DESKS[key]
    row = PROFILES[key]
    assert (row["sku"], row["sample_days"], row["activation"], row["owner"]) == DESKS[key]
    priority, limit = ("priority", 4) if batch else ("sample", 12)
    form = Inquiry(
        token=core.code("R"),
        lang=lang,
        service="sample",
        market="east",
        channel="partner",
        quantity=quantity,
        question=q,
        consent=True,
        version=edition(key),
    )
    rejection = deny(
        lambda: capture(key, form.model_copy(update={"consent": False})), "consent", 422
    )
    assert metrics(key, "sales")["total"] == 0
    ticket = capture(key, form)
    assert capture(key, form) == ticket and metrics(key, "sales")["total"] == 1
    item = one(key, ticket["id"], "sales")
    assert (item["team"], item["priority"], item["stage"]) == (owner, priority, "inbox")
    elapsed = (
        datetime.fromisoformat(item["due"]) - datetime.fromisoformat(item["opened"])
    ).total_seconds()
    assert elapsed == limit * 3600
    answer = item["advice"]
    assert answer["route"] == "review" and answer["review_required"]
    assert len(answer["evidence"]) == 1
    card = answer["evidence"][0]["document"]
    assert card["id"] == f"{sku}/proof/{lang}" and str(days) in card["content"]
    assert answer["draft"] == card["content"]
    trail = [item["label"]]
    for step, stage, extra in [
        ("approve", "ready", {"reply": answer["draft"]}),
        ("follow", "followed", {"days": 3}),
        ("sample", "sample", {"days": 5}),
        ("won", "won", {}),
        ("erase", "erased", {}),
    ]:
        instruction = Update(
            token=core.code("U"),
            step=step,
            revision=item["rev"],
            checked=True,
            memo="合成试样已复核",
            **extra,
        )
        if step == "approve":
            deny(
                lambda request=instruction: update(key, ticket["id"], request, "manager"),
                "role",
                403,
            )
        item = update(key, ticket["id"], instruction, "sales")
        assert item["stage"] == stage
        assert item["rev"] == instruction.revision + 1
        trail.append(item["label"])
        if stage == "won":
            totals = metrics(key, "sales")
            assert totals["total"] == totals["won"] == totals["language"][lang] == 1
    assert not any(item[k] for k in ("prompt", "reply", "touches", "advice", "consent"))
    assert metrics(key, "manager")["total"] == metrics(key, "manager")["won"] == 0
    old = deny(lambda: capture(key, form), "erased", 409)
    return {
        "key": key,
        "sector": row["sector"],
        "sku": sku,
        "product": row["product"]["zh"],
        "question": q,
        "lang": lang,
        "quantity": quantity,
        "threshold": threshold,
        "owner": owner,
        "priority": SETTINGS["routing"]["priorities"][priority],
        "limit": limit,
        "days": days,
        "quote": card["content"],
        "card": card["id"],
        "version": card["version"],
        "stamp": card["fingerprint"],
        "stages": trail,
        "consent_missing": rejection,
        "replay_after_withdrawal": old,
    }


def calibrate():
    """Simulate a shop changing the wall limit after approval. Never touch the work volume."""
    sample = next(t for t in CASES if t["id"] == "J-02")
    form = wb.Draft(
        idea=Idea(kind="pendant", prompt=sample["prompt"]),
        measures={**sample["measure"], "wall": 0.68},
        workshop="J1",
    )
    first = wb.save(form, "designer")
    assert first["status"] == "pending"
    checked = wb.review(
        first["id"],
        wb.Review(
            decision="approved", stamp=first["style"]["stamp"], note="样稿按原上限与下限复核"
        ),
        "reviewer",
    )
    assert checked["status"] == "approved"
    with core.unit() as conn:
        shop = wb.shop(conn, "J1")
        assert shop["caps"]["minWall"] == 0.68
        assert wb.require_approved(conn, first["id"])["status"] == "approved"
    setup = wb.Setup(
        revision=shop["revision"],
        caps={**shop["caps"], "minWall": 0.70},
        note="换模试制，重新核对最薄处",
    )
    wb.update("J1", setup, "manager")
    saved = wb.one(first["id"])
    assert saved["outdated"] and saved["report"] == first["report"]
    with core.unit() as conn:
        reject = deny(lambda: wb.require_approved(conn, first["id"]), "revision", 409)
    current = wb.save(form, "designer")
    assert current["status"] == "blocked" and current["report"]["failed"] == ["cast_wall"]
    wall = next(row for row in current["report"]["checks"] if row["id"] == "cast_wall")
    assert wall["proposal"] == wall["bound"] == 0.70
    revision = wb.save(
        form.model_copy(update={"measures": {**form.measures, "wall": 0.70}}), "designer"
    )
    assert revision["status"] == "pending"
    return {
        "id": sample["id"],
        "station": "J1",
        "original": shop["caps"]["minWall"],
        "new": wall["bound"],
        "old_authorization": reject,
        "retained": saved["report"] == first["report"],
        "next": revision["status"],
    }


def run():
    if not __debug__:
        raise RuntimeError("请在标准解释器下复核")
    work = list(pieces())
    assert set(DESKS) == set(PROFILES) and len(DESKS) == 6
    rows = []
    with (
        tempfile.TemporaryDirectory(prefix="isle-readback-") as folder,
        patch.object(core, "STORE", Path(folder)),
    ):
        core.init()
        for key, (_, _, trigger, _) in DESKS.items():
            assert assist(key, "zh", "能给最终报价吗？")["route"] == "manual"
            for lang, q in QUESTIONS.items():
                for quantity in (trigger - 1, trigger):
                    rows.append(run_inquiry(key, lang, q, quantity, quantity == trigger))
        calibration = calibrate()
    assert len(rows) == 36
    return {"work": work, "desks": rows, "calibration": calibration}


def encode(payload):
    return (json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode(
        "utf-8"
    )


def main():
    if sys.argv[1:] not in ([], ["--json"]):
        raise SystemExit("python -m tools.proofbook [--json]")
    result = run()
    body = encode(result)
    if sys.argv[1:]:
        sys.stdout.buffer.write(body)
    else:
        import hashlib

        print("18 原稿判例 · 10 次独立改稿 · 复验后均待工艺师审核")
        print("6 行业 × 3 语言 × 2 种数量 · 36 笔合成询盘完成跟进、撤回与重放检查")
        print("J1 变更 · 旧结论不再放行，保留原稿判据，修正后需再次复核")
        print("proof.json SHA256", hashlib.sha256(body).hexdigest())


if __name__ == "__main__":
    main()
