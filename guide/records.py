"""Bundle read-only training artifacts from the public fixture set. Never read a running database."""

import csv
import hashlib
import re
from io import BytesIO, StringIO
from zipfile import ZipFile, ZipInfo

from atelier.core import ROOT
from tools.proofbook import encode, run

DOCS = ROOT / "docs"
OUT = DOCS / "reader"
SHEET = "970a1a1848a2fedf727d5d1f12b3cba8b901d1a44f542a63bab7c2eb89b6f595"


def table(head, rows):
    f = StringIO(newline="")
    writer = csv.writer(f)
    writer.writerow(head)
    for data in rows:
        assert all(
            not isinstance(x, str) or not x.lstrip().startswith(("=", "@", "+", "-", "\t", "\r"))
            for x in data
        )
        writer.writerow(data)
    return f.getvalue().encode("utf-8-sig")


def readable(filename):
    # List repo paths without promising an offline copy of the linked code or screens.
    text = (DOCS / filename).read_text(encoding="utf8")
    return re.sub(r"!?\[([^\]]*)\]\(([^)]+)\)", r"\1（\2）", text).encode("utf8")


def packet(report):
    sheet = (OUT / "workshop.xlsx").read_bytes()
    assert hashlib.sha256(sheet).hexdigest() == SHEET, "请核对原始核验册版本"
    raw = encode(report)
    digest = hashlib.sha256(raw).hexdigest()
    entries = {
        "00-guide.txt": f"""屿造工艺工作站　复核资料

01　打开工作簿，在两张试算表的黄色单元格里换工位或填尺寸。
先看 J-03，镶口边宽从 0.180 调成 0.340 后，主石仍超限。再将石径从 7 改为 6。
再看 W-02，榫宽从 2 调为 3.360，恰好达到 16 毫米木料的下限。
切换原稿前要清空试改栏。原稿和预期在末页。逐件复核页用公式重算原稿，试改不覆盖原稿。

02　对照 18 件原稿、10 次复测及各自受限原因。改法来自事先指定的尺寸或提示词。
03　对比 36 条询盘。木作 79 件和 80 件的处理时限与分派类别不同，确认列出相同的知识卡。
04　带证据字段的完整记录，包括拒收未经同意的询盘、核稿、跟进、模拟成交与撤回。
05　工作站只读基准输出。
06 至 10　按验收表、驻企手册、木作样档、赛事执行手册和差异登记表走查。文中路径对应源码仓库，离线包不附完整代码。

在已启动工作站的仓库根目录运行
docker compose exec -T workshop python -m tools.proofbook --json > replay.json
核对 replay.json 与 04-proof.json 两份文件的 SHA256
{digest}

如需按原始项目流程复验，运行 ./verify.sh。所有产品、工位、订单、询盘和评审均为合成演练。
仅代表指定规则下的结果。送审条件、工艺师批准、商用许可和实际生产应分别核对。
""".encode("utf-8-sig"),
        "01-workshop.xlsx": sheet,
        "02-work.csv": table(
            [
                "编号",
                "名称",
                "工位",
                "提示词",
                "预期限制",
                "实际限制",
                "限制原因",
                "修改依据",
                "原始判定",
                "复测判定",
            ],
            (
                [
                    s["id"],
                    s["title"],
                    s["workshop"],
                    s["prompt"],
                    " / ".join(s["expected"]) or "无",
                    " / ".join(s["observed"]) or "无",
                    " / ".join(x["reason"] for x in s["issues"]),
                    " / ".join(x["change"] for x in s["issues"]),
                    s["decision"],
                    s["after"] or "原稿无需改动",
                ]
                for s in report["work"]
            ),
        ),
        "03-service.csv": table(
            [
                "行业",
                "款号",
                "语言",
                "问题",
                "数量",
                "批量起点",
                "负责小组",
                "队列",
                "处理时限（小时）",
                "参考样期（自然日）",
                "知识卡",
                "版本",
                "指纹",
                "答复草稿",
                "阶段",
                "未同意时",
                "撤回后重放",
            ],
            (
                [
                    r[k]
                    for k in (
                        "sector",
                        "sku",
                        "lang",
                        "question",
                        "quantity",
                        "threshold",
                        "owner",
                        "priority",
                        "limit",
                        "days",
                        "card",
                        "version",
                        "stamp",
                        "quote",
                    )
                ]
                + [" / ".join(r["stages"]), r["consent_missing"], r["replay_after_withdrawal"]]
                for r in report["desks"]
            ),
        ),
        "04-proof.json": raw,
        "05-baseline.txt": (DOCS / "baseline.txt").read_bytes(),
        "06-acceptance.txt": readable("verification.md"),
        "07-handover.txt": readable("fde.md"),
        "08-wood.txt": readable("fde-wood.md"),
        "09-competition.txt": readable("festival.md"),
        "10-handover.txt": readable("handover.md"),
    }
    bundle = BytesIO()
    with ZipFile(bundle, "w") as pack:
        for name, payload in sorted(entries.items()):
            file = ZipInfo(name, (2026, 1, 1, 0, 0, 0))
            file.external_attr = 0o100644 << 16
            pack.writestr(file, payload)
    return bundle.getvalue()


def prepare_records():
    report = run()
    (OUT / "proof.json").write_bytes(encode(report))
    (OUT / "review.zip").write_bytes(packet(report))
