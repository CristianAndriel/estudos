"""Build the interactive English study roadmap (one self-contained HTML file).

Usage: python build.py            (run from any folder)
Reads the week data in semanas_1.py .. semanas_4.py and writes ../index.html.
"""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "index.html"
PHASE_FILES = ["semanas_1.py", "semanas_2.py", "semanas_3.py", "semanas_4.py"]
BC = "https://learnenglish.britishcouncil.org/free-resources/grammar/"
MIN_WORDS, MAX_WORDS = 70, 100


def load_weeks() -> list:
    weeks = []
    for name in PHASE_FILES:
        spec = importlib.util.spec_from_file_location(name[:-3], HERE / name)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        weeks.extend(module.WEEKS)
    return weeks


def parse_vocab(raw: str, week: int) -> list:
    pairs = []
    for item in raw.split("|"):
        item = item.strip()
        if not item:
            continue
        if "=" not in item:
            raise ValueError(f"week {week}: vocab item without '=': {item!r}")
        en, pt = item.split("=", 1)
        pairs.append([en.strip(), pt.strip()])
    if not MIN_WORDS <= len(pairs) <= MAX_WORDS:
        raise ValueError(f"week {week}: {len(pairs)} vocab items (need {MIN_WORDS}-{MAX_WORDS})")
    return pairs


def grammar_url(week: dict) -> str:
    if week.get("gurl"):
        return BC + week["gurl"]
    query = week["gq"].replace(" ", "+")
    return f"https://www.google.com/search?q=site%3Alearnenglish.britishcouncil.org+{query}"


def to_json(weeks: list) -> str:
    data = []
    for i, w in enumerate(weeks, start=1):
        if w["n"] != i:
            raise ValueError(f"week numbering broken at {i}: got {w['n']}")
        data.append({
            "n": w["n"], "tema": w["tema"], "kw": w["kw"], "can": w["can"],
            "gram": w["gram"], "gurl": grammar_url(w), "licao": w.get("licao"),
            "vocab": parse_vocab(w["vocab"], w["n"]),
            "roleplay": w["roleplay"], "escrita": w["escrita"],
            "check": w["n"] % 13 == 0,
        })
    return json.dumps(data, ensure_ascii=False, separators=(",", ":"))


def main() -> None:
    weeks = load_weeks()
    payload = to_json(weeks)
    template = (HERE / "template.html").read_text(encoding="utf-8")
    html = template.replace("/*__WEEKS__*/[]", payload)
    OUT.write_text(html, encoding="utf-8")
    total = sum(len(w["vocab"].split("|")) for w in weeks)
    print(f"wrote {OUT} ({len(weeks)} weeks, ~{total} vocab items)")


if __name__ == "__main__":
    main()
