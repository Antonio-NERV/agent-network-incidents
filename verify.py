"""Offline release checks, including the chart. The historical logs are not required."""
import sys
from xml.etree import ElementTree

sys.dont_write_bytecode = True
from analyze import ROOT, analyze, render, require, table


def verify():
    counts = {"cases": 6, "windows": 9, "patterns": 15, "case_a": 10,
              "relay": 6, "contrast": 5}
    files = {p.stem for p in (ROOT / "data").glob("*.csv")}
    require(set(counts) == files, "File list")
    for key, n in counts.items():
        rows = table(key)
        require(len(rows) == n and all(None not in r for r in rows), key)
    s = analyze()
    require(s["review_cases"] == list("ABCDE") and s["comparison_cases"] == ["F"],
            "Cohort definitions")
    require(s["original_windows"] == "B1 B2 C1 D1 E0 E1".split(), "Review windows")
    require(s["context_windows"] == "D0 D2 E2".split(), "Context windows")
    require(s["reused_rounds"] == 31, "Overlap")
    expected = {
        "B1": (22, 0, [22, 0, 22], 0), "B2": (9, 9, [0, 0, 0], 9),
        "C1": (602, 602, [0, 0, 0], 602),
        "D0": (20, 0, [20] * 4, 0), "D1": (31, 23, [2, 5, 0, 1], 9),
        "D2": (3, 0, [3] * 4, 0),
        "E0": (90, 0, [90, 68, 89, 90], 0), "E1": (23, 17, [0, 6, 0, 0], 8),
        "E2": (5, 0, [5] * 4, 0),
    }
    for k, w in s["protocol_windows"].items():
        require((w["rounds"], w["none"], list(w["passed"].values()),
                 w["longest_none_reported"]) == expected[k], k)
        require(sum(w["missing"].values()) == int(k == "E0"), "Missing values")
    series = s["protocol_windows"]
    require(series["E0"]["missing"]["SS2022"] == 1, "Missing check")
    require(series["C1"]["span_s"] == 27167, "C end")
    for k, value in [("D1", [5, 29]), ("E1", [6, 23]), ("B1", None)]:
        require(series[k]["hy2_pass_given_anytls_miss"] == value, k)
    for w in table("windows"):
        if w["case_id"] in "DE":
            require(0 <= w["gateway_got"] <= w["gateway_sent"], "Gateway")
    e = s["relay_intervals"][3]
    require((e["status_200"], e["interior_200"], e["streams_with_output"])
            == (3, 0, 0), "E start censoring")
    a = s["case_a_first_180s"]
    require([a[k] for k in ("monitor_no_response", "background_200", "unfinished_checks")]
            == [28, 42, 18], "A")
    f = s["case_f"]
    require((f["preceding_3s"]["target_tcp"], f["preceding_3s"]["all_tcp"]) == (0, 1),
            "F pre-period")
    require((f["first_3s"]["stream_eof"], f["first_3s"]["first_retry"]) == (3, 3), "F")
    require([f["whole_minute"][k] for k in ("target_tcp", "all_tcp", "status_200",
            "status_502", "status_504")] == [40, 104, 18, 3, 0], "F full minute")
    svg = render(s)
    ElementTree.fromstring(svg)
    require((ROOT / "windows.svg").read_text(encoding="utf-8") == svg, "Figure")
    print("Verified 5 reviewed cases, 1 contrast, 9 windows, 6 CSV files and SVG.")


if __name__ == "__main__":
    verify()
