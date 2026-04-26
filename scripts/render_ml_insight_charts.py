#!/usr/bin/env python3
from pathlib import Path
import csv
import html

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


ROOT = Path("/Users/mac/Desktop/luckin")
ML_DIR = ROOT / "data" / "processed" / "ml"
OUTDIR = ROOT / "data" / "processed" / "ml_charts"


def setup_style():
    plt.style.use("seaborn-v0_8-whitegrid")
    plt.rcParams["font.sans-serif"] = [
        "Arial Unicode MS",
        "PingFang SC",
        "Hiragino Sans GB",
        "Microsoft YaHei",
        "SimHei",
        "DejaVu Sans",
    ]
    plt.rcParams["axes.unicode_minus"] = False
    plt.rcParams["figure.dpi"] = 160


def read_csv(path):
    with path.open("r", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def save_fig(fig, path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)


def chart1_story_vs_product(label_summary):
    rows = [r for r in label_summary if r["label"] in {"story", "product"}]
    label_map = {"story": "剧情叙事", "product": "产品口味"}
    colors = ["#E36F47", "#2C7FB8"]
    counts = [int(r["count"]) for r in rows]
    shares = [float(r["share"]) for r in rows]
    labels = [label_map[r["label"]] for r in rows]
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(labels, counts, color=colors)
    for bar, count, share in zip(bars, counts, shares):
        ax.text(bar.get_x() + bar.get_width() / 2, count + 8, f"{count}\n({share:.1%})", ha="center", va="bottom", fontsize=10)
    ax.set_title("Insight 1: 叙事驱动强于产品驱动")
    ax.set_ylabel("样本数")
    return fig


def chart2_product_sentiment(label_summary):
    row = next(r for r in label_summary if r["label"] == "product")
    pos = float(row["positive_share"])
    neg = float(row["negative_share"])
    other = max(0.0, 1 - pos - neg)
    values = [pos, neg, other]
    labels = ["正向", "负向", "其他/中性"]
    colors = ["#5BAE6E", "#D45C5C", "#C9CDD3"]
    fig, ax = plt.subplots(figsize=(7, 5))
    ax.pie(values, labels=labels, autopct=lambda x: f"{x:.1f}%", startangle=90, colors=colors, counterclock=False)
    ax.set_title("Insight 2: 产品讨论的情绪结构")
    return fig


def chart3_brand_mindset(label_summary):
    row = next(r for r in label_summary if r["label"] == "brand_association")
    vals = [float(row["share"]), float(row["positive_share"]), float(row["negative_share"])]
    labels = ["品牌心智占比", "品牌心智正向占比", "品牌心智负向占比"]
    colors = ["#C8A646", "#5BAE6E", "#D45C5C"]
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(labels, vals, color=colors)
    for bar, v in zip(bars, vals):
        ax.text(bar.get_x() + bar.get_width() / 2, v + 0.01, f"{v:.1%}", ha="center", va="bottom", fontsize=10)
    ax.set_ylim(0, max(vals) * 1.35)
    ax.set_title("Insight 3: 品牌心智已有沉淀，但规模仍有限")
    ax.set_ylabel("占比")
    return fig


def chart4_platform_roles(platform_summary):
    keep = [r for r in platform_summary if r["label"] in {"story", "product", "brand_association"}]
    label_order = ["story", "product", "brand_association"]
    label_map = {"story": "剧情叙事", "product": "产品口味", "brand_association": "品牌心智"}
    weibo_vals = [float(next(r["share_in_platform"] for r in keep if r["platform"] == "weibo" and r["label"] == label)) for label in label_order]
    xhs_vals = [float(next(r["share_in_platform"] for r in keep if r["platform"] == "xiaohongshu" and r["label"] == label)) for label in label_order]
    x = range(len(label_order))
    width = 0.35
    fig, ax = plt.subplots(figsize=(9, 5))
    bars1 = ax.bar([i - width / 2 for i in x], weibo_vals, width=width, color="#E36F47", label="微博")
    bars2 = ax.bar([i + width / 2 for i in x], xhs_vals, width=width, color="#2C7FB8", label="小红书")
    ax.set_xticks(list(x))
    ax.set_xticklabels([label_map[l] for l in label_order])
    ax.set_title("Insight 4: 平台角色分工")
    ax.set_ylabel("平台内占比")
    ax.legend()
    for bars in (bars1, bars2):
        for b in bars:
            ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.01, f"{b.get_height():.1%}", ha="center", va="bottom", fontsize=9)
    return fig


def chart5_negative_vs_product_engagement(label_summary):
    product = float(next(r["mean_engagement_pct"] for r in label_summary if r["label"] == "product"))
    negative = float(next(r["mean_engagement_pct"] for r in label_summary if r["label"] == "negative_feedback"))
    labels = ["负面反馈", "产品口味"]
    vals = [negative, product]
    colors = ["#D45C5C", "#2C7FB8"]
    fig, ax = plt.subplots(figsize=(8, 5))
    bars = ax.bar(labels, vals, color=colors)
    for b, v in zip(bars, vals):
        ax.text(b.get_x() + b.get_width() / 2, v + 0.01, f"{v:.2f}", ha="center", va="bottom", fontsize=10)
    ax.set_ylim(0, max(vals) * 1.3)
    ax.set_title("Insight 5: 负面反馈未压过产品类互动表现")
    ax.set_ylabel("平均互动分位")
    return fig


def chart6_stage_shift(stage_summary):
    order = ["preheat", "announce", "burst", "tail"]
    rows = [next(r for r in stage_summary if r["stage"] == s) for s in order]
    x = list(range(len(rows)))
    story = [float(r["story_share"]) for r in rows]
    negative = [float(r["negative_share"]) for r in rows]
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.plot(x, story, marker="o", linewidth=2.5, color="#E36F47", label="剧情叙事占比")
    ax.plot(x, negative, marker="o", linewidth=2.5, color="#D45C5C", label="负向情绪占比")
    ax.set_xticks(x)
    ax.set_xticklabels(["预热期", "官宣期", "爆发期", "长尾期"])
    ax.set_ylabel("占比")
    ax.set_title("Insight 6: 爆发期靠剧情放大，长尾期负向回流")
    ax.legend()
    return fig


def build_index(files):
    index_path = OUTDIR / "index.html"
    sections = []
    for title, filename, desc in files:
        sections.append(
            f"<section style='margin-bottom:28px;'><h2>{html.escape(title)}</h2><p>{html.escape(desc)}</p><img src='{html.escape(filename)}' style='max-width:100%;border:1px solid #ddd;'/></section>"
        )
    index_path.write_text(
        "<html><head><meta charset='utf-8'><title>ML Insight Charts</title>"
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;max-width:1100px;margin:32px auto;padding:0 16px;color:#222}h1{margin-bottom:24px}p{line-height:1.6}</style>"
        "</head><body><h1>Machine Learning Insight Charts</h1>"
        + "".join(sections)
        + "</body></html>",
        encoding="utf-8",
    )


def main():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    setup_style()
    label_summary = read_csv(ML_DIR / "label_summary.csv")
    platform_summary = read_csv(ML_DIR / "platform_label_summary.csv")
    stage_summary = read_csv(ML_DIR / "stage_summary.csv")

    outputs = [
        ("Insight 1", "insight_1_story_vs_product.png", "叙事驱动仍是联名的主导机制，剧情/婚礼叙事内容规模高于产品内容。"),
        ("Insight 2", "insight_2_product_sentiment.png", "产品与口味讨论已经形成第二层关注，并且情绪偏正向。"),
        ("Insight 3", "insight_3_brand_mindset.png", "品牌心智有沉淀，但规模仍明显小于事件叙事。"),
        ("Insight 4", "insight_4_platform_roles.png", "微博更偏事件传播，小红书更偏产品评价和品牌认知。"),
        ("Insight 5", "insight_5_engagement_compare.png", "负面反馈存在，但整体互动表现弱于产品类内容。"),
        ("Insight 6", "insight_6_stage_shift.png", "爆发期由剧情放大驱动，长尾期开始出现负向情绪回流。"),
    ]

    save_fig(chart1_story_vs_product(label_summary), OUTDIR / outputs[0][1])
    save_fig(chart2_product_sentiment(label_summary), OUTDIR / outputs[1][1])
    save_fig(chart3_brand_mindset(label_summary), OUTDIR / outputs[2][1])
    save_fig(chart4_platform_roles(platform_summary), OUTDIR / outputs[3][1])
    save_fig(chart5_negative_vs_product_engagement(label_summary), OUTDIR / outputs[4][1])
    save_fig(chart6_stage_shift(stage_summary), OUTDIR / outputs[5][1])
    build_index(outputs)

    print(f"output_dir={OUTDIR}")
    for _, filename, _ in outputs:
        print(filename)
    print("index.html")


if __name__ == "__main__":
    main()
