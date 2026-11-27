"""工具：按 JSON 画统一风格的统计图（PNG），插进飞书文档用。

  dafeiyu-chart <spec.json> --out chart.png
  dafeiyu-chart --example bar|hbar|stack|pie|line

spec 字段：
  type      bar（竖柱）| hbar（横条，类别多或名字长时用）| stack（横向堆叠，看各组构成或进度）| pie（环形占比）| line（趋势）
  title     图标题：说清是什么、截至何时，例如「各批次质检通过数（截至 11-23 14:00）」
  unit      数值单位，例如「题」「%」「元」
  labels    类别（x 轴或各扇区）
  series    [{"name": "已通过", "values": [...]}, ...]；pie 只用第一组
  note      图下方的一行小字：数据来源和口径
统一风格：Noto Sans CJK 中文字体、蓝紫邻近色系（status: done 用绿、problem 用红强调）、去掉多余边框、数值标在柱上。
"""
import argparse
import json
import os
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402

FONTS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "tools", "fonts")
PALETTE = ["#3370FF", "#7F3BF5", "#14C0FF", "#4954E6", "#A383F7", "#8FA9FF", "#B4C6FF", "#D3C2FB"]
ACCENT = {"done": "#34C724", "problem": "#F54A45", "muted": "#C9CDD4"}
EXAMPLES = {
    "bar": {"type": "bar", "title": "各批次质检通过数（截至 11-23 14:00）", "unit": "题",
            "labels": ["曼谷 1120", "首尔 1121", "供应商复用"], "series": [{"name": "已通过", "values": [242, 602, 189]}],
            "note": "来源：质检台账；口径：Oracle 3 次全过、NOP 3 次全 0"},
    "hbar": {"type": "hbar", "title": "各机器可交付题数", "unit": "题", "labels": ["six-1", "six-2", "six-3", "six-4"],
             "series": [{"name": "可交付", "values": [41, 38, 52, 29]}]},
    "stack": {"type": "stack", "title": "各批次质检状态", "unit": "题", "labels": ["曼谷 1120", "首尔 1121"],
              "series": [{"name": "已通过", "values": [200, 400], "status": "done"}, {"name": "待返修", "values": [30, 120], "status": "problem"},
                         {"name": "未质检", "values": [12, 82], "status": "muted"}]},
    "pie": {"type": "pie", "title": "通过题目的 ABC 分类", "unit": "题", "labels": ["A 类", "B 类", "C 类"],
            "series": [{"name": "题数", "values": [412, 455, 166]}]},
    "line": {"type": "line", "title": "每日质检通过数", "unit": "题", "labels": ["11-19", "11-20", "11-21", "11-22", "11-23"],
             "series": [{"name": "通过", "values": [80, 210, 330, 260, 153]}]},
}


def setup_font():
    for f in ("NotoSansCJKsc-Regular.otf", "NotoSansCJKsc-Bold.otf"):
        p = os.path.join(FONTS, f)
        if os.path.exists(p):
            font_manager.fontManager.addfont(p)
    plt.rcParams.update({"font.family": "Noto Sans CJK SC", "axes.unicode_minus": False, "font.size": 11,
                         "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#C9CDD4",
                         "axes.titleweight": "bold", "axes.titlesize": 14, "axes.titlepad": 14,
                         "xtick.color": "#4E5969", "ytick.color": "#4E5969", "axes.labelcolor": "#4E5969"})


def colors(series):
    out, i = [], 0
    for s in series:
        if s.get("status") in ACCENT:
            out.append(ACCENT[s["status"]])
        else:
            out.append(PALETTE[i % len(PALETTE)]); i += 1
    return out


def fmt(v, unit):
    v = round(v, 1) if isinstance(v, float) else v
    return f"{v:,}{'%' if unit == '%' else ''}"


def draw(spec, out):
    setup_font()
    kind, labels, series, unit = spec["type"], spec["labels"], spec["series"], spec.get("unit", "")
    n = len(labels)
    if kind == "pie":
        fig, ax = plt.subplots(figsize=(6.4, 5.2), dpi=200)
    elif kind in ("hbar", "stack"):
        fig, ax = plt.subplots(figsize=(8, max(2.6, 0.55 * n + 1.6)), dpi=200)
    else:
        fig, ax = plt.subplots(figsize=(max(6.4, 0.9 * n + 2), 4.4), dpi=200)
    cs = colors(series)
    if kind == "bar":
        width = 0.8 / len(series)
        for j, s in enumerate(series):
            xs = [i + (j - (len(series) - 1) / 2) * width for i in range(n)]
            bars = ax.bar(xs, s["values"], width * 0.9, color=cs[j], label=s["name"])
            ax.bar_label(bars, labels=[fmt(v, unit) for v in s["values"]], padding=3, fontsize=9, color="#1F2329")
        ax.set_xticks(range(n), labels)
        ax.set_ylabel(unit)
        ax.grid(axis="y", color="#EFF0F1"); ax.set_axisbelow(True)
    elif kind in ("hbar", "stack"):
        left = [0] * n
        for j, s in enumerate(series):
            if kind == "hbar" and len(series) > 1:
                h = 0.8 / len(series)
                ys = [i + (j - (len(series) - 1) / 2) * h for i in range(n)]
                bars = ax.barh(ys, s["values"], h * 0.9, color=cs[j], label=s["name"])
            else:
                bars = ax.barh(range(n), s["values"], 0.6, left=left if kind == "stack" else None, color=cs[j], label=s["name"])
            texts = [fmt(v, unit) if v else "" for v in s["values"]]
            ax.bar_label(bars, labels=texts, label_type="center" if kind == "stack" else "edge", padding=3, fontsize=9,
                         color="white" if kind == "stack" and s.get("status") != "muted" else "#1F2329")
            if kind == "stack":
                left = [a + b for a, b in zip(left, s["values"])]
        ax.set_yticks(range(n), labels); ax.invert_yaxis()
        ax.set_xlabel(unit)
        ax.grid(axis="x", color="#EFF0F1"); ax.set_axisbelow(True)
    elif kind == "pie":
        vals = series[0]["values"]; total = sum(vals) or 1
        wedges, _ = ax.pie(vals, colors=PALETTE[:len(vals)], startangle=90, counterclock=False,
                           wedgeprops={"width": 0.42, "edgecolor": "white", "linewidth": 2})
        ax.text(0, 0, f"{sum(vals):,}\n{unit}", ha="center", va="center", fontsize=16, fontweight="bold", color="#1F2329")
        ax.legend(wedges, [f"{l}  {v:,}（{100 * v / total:.0f}%）" for l, v in zip(labels, vals)], loc="center left",
                  bbox_to_anchor=(1, 0.5), frameon=False)
        ax.set_aspect("equal")
    elif kind == "line":
        for j, s in enumerate(series):
            ax.plot(labels, s["values"], marker="o", color=cs[j], linewidth=2, label=s["name"])
            for x, v in zip(labels, s["values"]):
                ax.annotate(fmt(v, unit), (x, v), textcoords="offset points", xytext=(0, 7), ha="center", fontsize=9)
        ax.set_ylabel(unit); ax.grid(axis="y", color="#EFF0F1")
    else:
        sys.exit(f"不认识的图类型 {kind}")
    if len(series) > 1 and kind != "pie":
        ax.legend(frameon=False, loc="lower right", bbox_to_anchor=(1, 1.0), ncol=min(4, len(series)), borderaxespad=0.2)
    ax.set_title(spec.get("title", ""), loc="left")
    if spec.get("note"):
        fig.text(0.01, 0.005, spec["note"], fontsize=8, color="#8F959E", ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.03 if spec.get("note") else 0, 1, 1))
    fig.savefig(out, bbox_inches="tight", facecolor="white")
    print(f"已画好 {out}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec", nargs="?")
    ap.add_argument("--out", default="chart.png")
    ap.add_argument("--example", choices=sorted(EXAMPLES))
    a = ap.parse_args()
    if a.example:
        print(json.dumps(EXAMPLES[a.example], ensure_ascii=False, indent=2)); return
    if not a.spec:
        ap.error("要给 spec.json")
    draw(json.load(open(a.spec, encoding="utf8")), a.out)


if __name__ == "__main__":
    main()
