from atelier.standards import proof


def run():
    rows = proof()
    for r in rows:
        print(
            r["id"],
            r["title"],
            r["observed"] or "待工艺师复核",
            "OK" if r["consistent"] else "CHECK",
        )
    negative = sum(bool(r["expected"]) for r in rows)
    if len(rows) < 10 or negative < 3 or not all(r["consistent"] for r in rows):
        raise SystemExit(1)
    print(len(rows), "cases,", negative, "negative · all matched")


if __name__ == "__main__":
    run()
