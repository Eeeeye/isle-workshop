"""One entry transfers integer cents from one local account to another.

This is a bounded simulator. There is no payment client or withdrawal route.
"""

from collections import Counter

from .core import now, require


def apportion(total, bps):
    valid = type(total) is int and total > 0 and all(type(v) is int and v > 0 for v in bps.values())
    require(valid and sum(bps.values()) == 10000, "分账金额或比例无效", "pricing")
    bases = {k: total * v // 10000 for k, v in bps.items()}
    rest = total - sum(bases.values())
    order = sorted(bps, key=lambda k: (-(total * bps[k] % 10000), k))
    for k in order[:rest]:
        bases[k] += 1
    require(sum(bases.values()) == total, "分账金额不守恒", "balance", 409)
    return bases


def entries(c, uid):
    return [
        dict(r) for r in c.execute("SELECT * FROM entries WHERE order_id=? ORDER BY seq", (uid,))
    ]


def balances(postings):
    net = Counter()
    for p in postings:
        net[p["source"]] -= p["cents"]
        net[p["target"]] += p["cents"]
    return dict(net)


def post(c, uid, kind, amount, weights=None):
    require(type(amount) is int and amount > 0, "台账金额应为正整数分")
    rows = entries(c, uid)
    if kind == "collect":
        require(not rows, "订单已入账", "balance", 409)
        src, parts = "buyer", {"held": amount}
    else:
        require(
            kind in ("refund", "share") and len(rows) == 1 and balances(rows).get("held") == amount,
            "待结算金额与订单不符",
            "balance",
            409,
        )
        src = "held"
        if kind == "share":
            require(weights and set(weights) == {"maker", "studio", "service"}, "缺少收款科目")
            parts = apportion(amount, weights)
        else:
            parts = {"buyer": amount}
    c.executemany(
        """INSERT INTO entries(order_id,kind,source,target,cents,recorded)
        VALUES(?,?,?,?,?,?)""",
        [(uid, kind, src, k, v, now()) for k, v in parts.items() if v],
    )
    net = balances(entries(c, uid))
    require(
        sum(net.values()) == 0 and net.get("held") == (amount if kind == "collect" else 0),
        "台账平衡检查未通过",
        "balance",
        409,
    )
    return parts
