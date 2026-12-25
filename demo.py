"""Build the offline Ukrainian viewer from the exported benchmark decisions."""
import csv
import json

from benchmark import DATA, METHODS, OUT, ROOT

LABELS = ["Точний збіг", "Схожість слів", "Виконавець і строк", "Гібридна перевірка"]
VARIANTS = {
    "identity": "Без змін",
    "reorder": "Інший порядок",
    "light": "Незначна правка",
    "free": "Вільний переказ",
    "owner": "Інший виконавець",
    "deadline": "Інший строк",
    "missing": "Пропущене завдання",
    "extra": "Зайве завдання",
    "swap": "Обмін виконавцями",
    "negation": "Заперечення",
    "quantity": "Змінена кількість",
    "opposite": "Протилежна дія",
}


def read(name):
    with (OUT / name).open(encoding="utf-8") as f:
        return list(csv.DictReader(f))


def load_records():
    records = {}
    flags = read("decisions.csv")
    with (DATA / "cases.jsonl").open(encoding="utf-8") as stream:
        for line, f in zip(stream, flags, strict=True):
            c = json.loads(line)
            if (any(c[k] != f[k] for k in ("meeting", "variant", "split"))
                    or int(c["defect"]) != int(f["defect"])):
                raise ValueError("Inconsistent case and decision records")
            if c["split"] == "test":
                group = records.setdefault(c["meeting"], {})
                if c["variant"] in group:
                    raise ValueError("Duplicate case")
                group[c["variant"]] = [c["reference"], c["candidate"], c["defect"],
                                       [int(f[m + "_flag"]) for m in METHODS]]
    if len(records) != 24 or any(g.keys() != VARIANTS.keys() for g in records.values()):
        raise ValueError("Expected 24 complete test meetings")
    return {mid: [group[k] for k in VARIANTS] for mid, group in records.items()}


def main():
    stats = {row["method"]: row for row in read("metrics.csv")}
    data = [LABELS, list(VARIANTS.values()), load_records()]
    payload = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", r"\u003c")
    bars = ""
    for lab, method in zip(LABELS, METHODS, strict=True):
        s = stats[method]
        value = float(s["balanced_accuracy"]) * 100
        pct = f"{value:.2f}".replace(".", ",")
        bars += (f'<tr><th>{lab}</th><td>{s["tp"]} / 192</td><td>{s["fp"]} / 96</td>'
                 f'<td><div class="score"><div class="line"><i style="width:{value}%"></i></div>'
                 f'<b>{pct}%</b></div></td></tr>')
    page = (ROOT / "viewer.html").read_text(encoding="utf-8")
    (OUT / "demo.html").write_text(page.replace("@DATA@", payload).replace("@BARS@", bars),
                                   encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
