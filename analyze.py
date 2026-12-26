"""Offline summaries for a frozen, de-identified case series (Python 3.9+)."""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ARMS = {
    "B": ("AnyTLS", "Hysteria2", "VLESS"),
    "C": ("AnyTLS", "Hysteria2", "VLESS"),
    "D": ("AnyTLS", "Hysteria2", "SS2022", "TrustTunnel"),
    "E": ("AnyTLS", "Hysteria2", "SS2022", "TrustTunnel"),
}
TEXT = {"case_id", "window", "phase", "cohort", "evidence_group", "observed",
        "unresolved", "pattern"}


def table(name):
    with (ROOT / "data" / (name + ".csv")).open(encoding="ascii", newline="") as f:
        return [{k: v if k in TEXT else (None if v == "" else int(v))
                 for k, v in row.items()} for row in csv.DictReader(f)]


def require(test, detail):
    if not test:
        raise ValueError(detail)


def totals(rows):
    return {k: sum(r[k] for r in rows) for k in rows[0] if k not in ("start_s", "stop_s")}


def summarize(window, rows):
    arms = ARMS[window["case_id"]]
    n = len(arms)
    mask = {r["pattern"]: r["rounds"] for r in rows}
    require(mask and len(mask) == len(rows), "Missing or duplicate outcome")
    require(all(len(k) == n and not set(k) - set("YNU") and v > 0
                for k, v in mask.items()), "Invalid outcome")
    count = sum(mask.values())
    passed = {name: sum(v for k, v in mask.items() if k[i] == "Y")
              for i, name in enumerate(arms)}
    unknown = {name: sum(v for k, v in mask.items() if k[i] == "U")
               for i, name in enumerate(arms)}
    none = mask.get("N" * n, 0)
    require(0 <= window["longest_none_rounds"] <= none, "Invalid run length")
    require(window["last_end_s"] >= window["first_end_s"], "Window reversed")
    # Require a recorded negative for the reference path and known Hysteria2 outcome.
    eligible = sum(v for k, v in mask.items() if k[0] == "N" and k[1] != "U")
    alt = sum(v for k, v in mask.items() if k.startswith("NY"))
    return dict(rounds=count, passed=passed, missing=unknown, none=none,
                all_passed=mask.get("Y" * n, 0),
                longest_none_reported=window["longest_none_rounds"],
                span_s=window["last_end_s"] - window["first_end_s"],
                hy2_pass_given_anytls_miss=([alt, eligible] if eligible else None))


def analyze():
    cases, windows, patterns = map(table, ("cases", "windows", "patterns"))
    primary = [row["case_id"] for row in cases if row["cohort"] == "review"]
    comparisons = [row["case_id"] for row in cases if row["cohort"] == "contrast"]
    require({x["window"] for x in windows} == {x["window"] for x in patterns},
            "Mismatched outcome keys")
    stats = {}
    for w in windows:
        key = w["window"]
        require(key not in stats and key[0] == w["case_id"], "Invalid window key")
        stats[key] = summarize(w, [r for r in patterns if r["window"] == key])
    a, f, relay = map(table, ("case_a", "contrast", "relay"))
    for r in relay:
        require(sum(r[k] for k in ("status_200", "status_502", "status_504"))
                == r["attempts"], "Status denominator")
        require(0 <= r["streams_with_output"] <= r["streams"] <= r["attempts"]
                and 0 <= r["interior_200"] <= r["status_200"], "Relay counts")
    early = [r for r in a if 0 <= r["start_s"] < 180]
    pre = [r for r in f if r["start_s"] == -3 and r["stop_s"] == 0]
    first = [r for r in f if r["start_s"] == 0 and r["stop_s"] == 3]
    return dict(review_cases=primary, comparison_cases=comparisons,
                original_windows=[w["window"] for w in windows if w["original_window"]],
                context_windows=[w["window"] for w in windows if not w["original_window"]],
                reused_rounds=stats["B1"]["rounds"] + stats["B2"]["rounds"],
                protocol_windows=stats, relay_intervals=relay,
                case_a_first_180s=totals(early),
                case_f=dict(preceding_3s=totals(pre), first_3s=totals(first),
                            whole_minute=totals(f)))


def render(result):
    """One equal-length bar per primary window. Labels give exact counts."""
    items = [r for r in table("windows") if r["phase"] == "primary"]
    out = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 940 470" role="img">',
           '<title>Rounds without a successful protocol check / 各协议均未通过的轮次</title>',
           '<rect width="940" height="470" fill="#f8fbfa"/>',
           '<g font-family="Arial, sans-serif" fill="#102b39">']

    def text(x, y, s, size=18, bold=False):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{700 if bold else 400}">{s}</text>')

    text(32, 43, "When did every path miss the expected response?", 26, True)
    text(32, 78, "同机各协议均未取得预期响应的轮次", 21, True)
    text(32, 125, "Window / 窗口", 16)
    text(185, 125, "No passes / 全未通过", 16)
    text(634, 125, "Rounds / 轮数", 16)
    text(784, 125, "Longest run", 16)
    text(784, 145, "最长连续轮数", 15)
    for i, w in enumerate(items):
        key = w["window"]
        s = result["protocol_windows"][key]
        y = 181 + i * 46
        text(33, y, key, 20, True)
        text(87, y, f'{len(s["passed"])} paths', 16)
        out.append(f'<rect x="185" y="{y-17}" width="414" height="19" fill="#dce6e9"/>')
        width = 414 * s["none"] / s["rounds"]
        out.append(f'<rect x="185" y="{y-17}" width="{width:.3f}" height="19" fill="#ac421f"/>')
        text(634, y, f'{s["none"]} / {s["rounds"]}', 19, True)
        text(806, y, s["longest_none_reported"], 19)
    text(32, 416, "Five windows from four cases. Repeated rounds can describe one interruption.", 17)
    text(32, 446, "五个主窗口来自四个案例。连续多轮可能属于同一次异常。", 17)
    return "\n".join(out + ["</g>", "</svg>", ""])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--svg", action="store_true", help="Print SVG instead of JSON")
    args = parser.parse_args()
    summary = analyze()
    if args.svg:
        print(render(summary), end="")
    else:
        print(json.dumps(summary, indent=2, sort_keys=True))
