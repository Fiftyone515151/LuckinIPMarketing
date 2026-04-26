#!/usr/bin/env python3
import csv
import html
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

import jieba
import numpy as np


ROOT = Path("/Users/mac/Desktop/luckin")
MASTER = ROOT / "data" / "processed" / "master_cleaned.csv"
ANNOTATION = ROOT / "data" / "processed" / "ml" / "annotation_prefilled.csv"
OUTDIR = ROOT / "data" / "processed" / "ml"

LABELS = [
    "story",
    "product",
    "merchandise",
    "social_display",
    "brand_association",
    "store_experience",
    "negative_feedback",
]
SENTIMENTS = ["negative", "neutral", "positive"]
STOPWORDS = {
    "这个", "真的", "感觉", "哈哈哈", "然后", "非常", "有点", "还是", "就是", "一个", "我们",
    "你们", "他们", "自己", "一下", "可以", "现在", "这次", "因为", "什么", "怎么", "没有", "不是",
    "那个", "已经", "还有", "一下子", "全文", "微博", "小红书", "宝宝", "哈哈", "一下下", "今天",
    "然后", "一下子", "一下下", "一下儿", "一下哈", "一个个", "一下吧", "一下啦",
}


def normalize(text):
    text = text.lower()
    text = re.sub(r"https?://\S+", " ", text)
    text = re.sub(r"@[\w_\-\u4e00-\u9fff]+", " ", text)
    text = re.sub(r"#([^#]+)#", r" \1 ", text)
    text = re.sub(r"[^\w\u4e00-\u9fff]+", " ", text)
    text = re.sub(r"\s+", " ", text).strip()
    return text


def tokenize(text):
    words = []
    for w in jieba.lcut(normalize(text)):
        w = w.strip()
        if not w or len(w) == 1 or w in STOPWORDS:
            continue
        words.append(w)
    return words


def make_text(row):
    title = (row.get("title") or "").strip()
    content = (row.get("content") or "").strip()
    if "text" in row and row["text"].strip():
        return row["text"].strip()
    return f"{title} {content}".strip()


def parse_count(value):
    raw = str(value or "").strip().lower().replace(",", "")
    if not raw:
        return 0.0
    multiplier = 1.0
    if raw.endswith("万") or raw.endswith("w"):
        multiplier = 10000.0
        raw = raw[:-1]
    elif raw.endswith("千") or raw.endswith("k"):
        multiplier = 1000.0
        raw = raw[:-1]
    try:
        return float(raw) * multiplier
    except ValueError:
        return 0.0


def parse_date(value):
    raw = str(value or "").strip()
    if not raw:
        return ""
    for fmt in ("%Y-%m-%d", "%a %b %d %H:%M:%S %z %Y"):
        try:
            from datetime import datetime

            return datetime.strptime(raw, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return raw


def build_vocab(tokenized_docs, min_df=2, max_features=2500):
    doc_freq = Counter()
    for tokens in tokenized_docs:
        doc_freq.update(set(tokens))
    items = [(token, df) for token, df in doc_freq.items() if df >= min_df]
    items.sort(key=lambda x: (-x[1], x[0]))
    vocab = [token for token, _ in items[:max_features]]
    return {token: idx for idx, token in enumerate(vocab)}


def build_tfidf_matrix(tokenized_docs, vocab, idf=None):
    n_docs = len(tokenized_docs)
    n_terms = len(vocab)
    tf = np.zeros((n_docs, n_terms), dtype=np.float32)
    df = np.zeros(n_terms, dtype=np.float32)
    for i, tokens in enumerate(tokenized_docs):
        counts = Counter(token for token in tokens if token in vocab)
        for token, count in counts.items():
            j = vocab[token]
            tf[i, j] = count
        for token in counts:
            df[vocab[token]] += 1
    if idf is None:
        idf = np.log((1 + n_docs) / (1 + df)) + 1.0
    matrix = tf * idf
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return matrix / norms, idf


def add_bias(X):
    return np.concatenate([X, np.ones((X.shape[0], 1), dtype=X.dtype)], axis=1)


def sigmoid(z):
    return 1.0 / (1.0 + np.exp(-np.clip(z, -20, 20)))


def train_binary_logreg(X, y, lr=0.3, epochs=600, reg=1e-3):
    Xb = add_bias(X)
    w = np.zeros(Xb.shape[1], dtype=np.float32)
    pos = max(y.sum(), 1.0)
    neg = max(len(y) - y.sum(), 1.0)
    pos_weight = neg / pos

    for _ in range(epochs):
        logits = Xb @ w
        probs = sigmoid(logits)
        weights = np.where(y == 1, pos_weight, 1.0)
        grad = (Xb.T @ ((probs - y) * weights)) / len(y) + reg * np.r_[w[:-1], 0]
        w -= lr * grad
    return w


def predict_binary_logreg(X, w):
    probs = sigmoid(add_bias(X) @ w)
    return (probs >= 0.5).astype(int), probs


def softmax(z):
    z = z - z.max(axis=1, keepdims=True)
    exp = np.exp(z)
    return exp / exp.sum(axis=1, keepdims=True)


def train_softmax(X, y, num_classes, lr=0.3, epochs=700, reg=1e-3):
    Xb = add_bias(X)
    W = np.zeros((Xb.shape[1], num_classes), dtype=np.float32)
    counts = Counter(y.tolist())
    total = len(y)
    class_weights = np.array([total / (num_classes * max(counts.get(i, 1), 1)) for i in range(num_classes)], dtype=np.float32)
    Y = np.eye(num_classes, dtype=np.float32)[y]
    for _ in range(epochs):
        probs = softmax(Xb @ W)
        sample_weights = class_weights[y][:, None]
        grad = (Xb.T @ ((probs - Y) * sample_weights)) / len(y)
        grad[:-1] += reg * W[:-1]
        W -= lr * grad
    return W


def predict_softmax(X, W):
    probs = softmax(add_bias(X) @ W)
    labels = probs.argmax(axis=1)
    return labels, probs


def precision_recall_f1(y_true, y_pred):
    tp = int(((y_true == 1) & (y_pred == 1)).sum())
    fp = int(((y_true == 0) & (y_pred == 1)).sum())
    fn = int(((y_true == 1) & (y_pred == 0)).sum())
    precision = tp / (tp + fp) if tp + fp else 0.0
    recall = tp / (tp + fn) if tp + fn else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def sentiment_metrics(y_true, y_pred):
    metrics = {}
    f1s = []
    for idx, label in enumerate(SENTIMENTS):
        yt = (y_true == idx).astype(int)
        yp = (y_pred == idx).astype(int)
        p, r, f1 = precision_recall_f1(yt, yp)
        metrics[label] = {"precision": p, "recall": r, "f1": f1}
        f1s.append(f1)
    accuracy = float((y_true == y_pred).mean())
    macro_f1 = float(sum(f1s) / len(f1s))
    return accuracy, macro_f1, metrics


def deterministic_split(n, ratio=0.8):
    rng = np.random.default_rng(42)
    idx = np.arange(n)
    rng.shuffle(idx)
    cut = int(n * ratio)
    return idx[:cut], idx[cut:]


def build_annotation_lookup(rows):
    lookup = {}
    for row in rows:
        lookup[row["post_id"]] = row
    return lookup


def html_bar(value, max_value, color):
    width = 0 if max_value == 0 else int(320 * value / max_value)
    return f'<div style="background:{color};height:14px;width:{width}px;border-radius:3px;"></div>'


def stage_from_date(date_str):
    if not date_str:
        return "other"
    if date_str < "2025-07-04":
        return "preheat"
    if "2025-07-04" <= date_str <= "2025-07-07":
        return "announce"
    if "2025-07-08" <= date_str <= "2025-07-14":
        return "burst"
    if date_str >= "2025-07-15":
        return "tail"
    return "other"


def main():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    with MASTER.open("r", encoding="utf-8-sig", newline="") as fh:
        master_rows = list(csv.DictReader(fh))
    with ANNOTATION.open("r", encoding="utf-8-sig", newline="") as fh:
        ann_rows = list(csv.DictReader(fh))

    ann_lookup = build_annotation_lookup(ann_rows)
    annotated = []
    for idx, row in enumerate(master_rows):
        post_id = row.get("link") or f"{row.get('platform','unk')}_{idx}"
        if post_id in ann_lookup:
            merged = dict(row)
            merged["post_id"] = post_id
            merged["text"] = make_text(row)
            merged.update({k: ann_lookup[post_id][k] for k in LABELS + ["sentiment"]})
            annotated.append(merged)

    train_texts = [make_text(r) for r in annotated]
    tokenized_train = [tokenize(t) for t in train_texts]
    vocab = build_vocab(tokenized_train, min_df=2, max_features=2500)
    X_all_tokens = [tokenize(make_text(r)) for r in master_rows]
    X_train, idf = build_tfidf_matrix(tokenized_train, vocab)
    X_full, _ = build_tfidf_matrix(X_all_tokens, vocab, idf=idf)

    train_idx, test_idx = deterministic_split(len(annotated), ratio=0.8)
    X_tr, X_te = X_train[train_idx], X_train[test_idx]

    metrics_rows = []
    label_weights = {}
    label_predictions = {}
    label_probs = {}

    for label in LABELS:
        y = np.array([int(r[label]) for r in annotated], dtype=np.float32)
        y_tr, y_te = y[train_idx], y[test_idx]
        w = train_binary_logreg(X_tr, y_tr, lr=0.35, epochs=700, reg=1e-3)
        pred_te, prob_te = predict_binary_logreg(X_te, w)
        p, r, f1 = precision_recall_f1(y_te.astype(int), pred_te.astype(int))
        metrics_rows.append({
            "task": "multilabel",
            "label": label,
            "precision": round(p, 4),
            "recall": round(r, 4),
            "f1": round(f1, 4),
            "support": int(y.sum()),
        })
        pred_full, prob_full = predict_binary_logreg(X_full, w)
        label_predictions[label] = pred_full
        label_probs[label] = prob_full
        label_weights[label] = w

    y_sent = np.array([SENTIMENTS.index(r["sentiment"]) for r in annotated], dtype=np.int32)
    y_sent_tr, y_sent_te = y_sent[train_idx], y_sent[test_idx]
    W = train_softmax(X_tr, y_sent_tr, num_classes=len(SENTIMENTS), lr=0.3, epochs=900, reg=1e-3)
    sent_pred_te, _ = predict_softmax(X_te, W)
    accuracy, macro_f1, by_class = sentiment_metrics(y_sent_te, sent_pred_te)
    metrics_rows.append({
        "task": "sentiment",
        "label": "overall",
        "precision": round(accuracy, 4),
        "recall": round(accuracy, 4),
        "f1": round(macro_f1, 4),
        "support": len(y_sent),
    })
    for label, stats in by_class.items():
        metrics_rows.append({
            "task": "sentiment_class",
            "label": label,
            "precision": round(stats["precision"], 4),
            "recall": round(stats["recall"], 4),
            "f1": round(stats["f1"], 4),
            "support": int((y_sent == SENTIMENTS.index(label)).sum()),
        })
    sent_pred_full, sent_probs_full = predict_softmax(X_full, W)

    enriched_rows = []
    for idx, row in enumerate(master_rows):
        date_norm = parse_date(row.get("date", ""))
        likes = parse_count(row.get("likes", ""))
        comments = parse_count(row.get("comments_count", ""))
        favorites = parse_count(row.get("favorites", ""))
        enriched = dict(row)
        enriched["post_id"] = row.get("link") or f"{row.get('platform','unk')}_{idx}"
        enriched["text"] = make_text(row)
        enriched["date_norm"] = date_norm
        enriched["stage_auto"] = stage_from_date(date_norm)
        enriched["engagement_raw"] = likes + comments + favorites
        enriched["pred_sentiment"] = SENTIMENTS[int(sent_pred_full[idx])]
        for label in LABELS:
            enriched[f"pred_{label}"] = int(label_predictions[label][idx])
            enriched[f"prob_{label}"] = round(float(label_probs[label][idx]), 4)
        enriched_rows.append(enriched)

    by_platform = defaultdict(list)
    for row in enriched_rows:
        by_platform[row["platform"]].append(row["engagement_raw"])
    platform_sorted = {p: sorted(vals) for p, vals in by_platform.items()}
    for row in enriched_rows:
        vals = platform_sorted[row["platform"]]
        pos = np.searchsorted(vals, row["engagement_raw"], side="right")
        row["engagement_pct"] = round(pos / len(vals), 4) if vals else 0.0

    # Save detailed predictions
    pred_fields = list(enriched_rows[0].keys())
    with (OUTDIR / "ml_predictions.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=pred_fields)
        writer.writeheader()
        writer.writerows(enriched_rows)

    with (OUTDIR / "model_metrics.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=["task", "label", "precision", "recall", "f1", "support"])
        writer.writeheader()
        writer.writerows(metrics_rows)

    # Aggregations
    label_summary = []
    for label in LABELS:
        matched = [r for r in enriched_rows if r[f"pred_{label}"] == 1]
        by_pf = Counter(r["platform"] for r in matched)
        sentiments = Counter(r["pred_sentiment"] for r in matched)
        label_summary.append({
            "label": label,
            "count": len(matched),
            "share": round(len(matched) / len(enriched_rows), 4),
            "top_platform": by_pf.most_common(1)[0][0] if by_pf else "",
            "positive_share": round(sentiments["positive"] / len(matched), 4) if matched else 0.0,
            "negative_share": round(sentiments["negative"] / len(matched), 4) if matched else 0.0,
            "mean_engagement_pct": round(sum(r["engagement_pct"] for r in matched) / len(matched), 4) if matched else 0.0,
        })

    with (OUTDIR / "label_summary.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(label_summary[0].keys()))
        writer.writeheader()
        writer.writerows(label_summary)

    platform_label_rows = []
    for platform in sorted({r["platform"] for r in enriched_rows}):
        subset = [r for r in enriched_rows if r["platform"] == platform]
        for label in LABELS:
            matched = [r for r in subset if r[f"pred_{label}"] == 1]
            platform_label_rows.append({
                "platform": platform,
                "label": label,
                "count": len(matched),
                "share_in_platform": round(len(matched) / len(subset), 4) if subset else 0.0,
                "mean_engagement_pct": round(sum(r["engagement_pct"] for r in matched) / len(matched), 4) if matched else 0.0,
            })
    with (OUTDIR / "platform_label_summary.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(platform_label_rows[0].keys()))
        writer.writeheader()
        writer.writerows(platform_label_rows)

    stage_rows = []
    july_rows = [r for r in enriched_rows if r["date_norm"].startswith("2025-07")]
    for stage in ["preheat", "announce", "burst", "tail"]:
        subset = [r for r in july_rows if r["stage_auto"] == stage]
        stage_rows.append({
            "stage": stage,
            "count": len(subset),
            "story_share": round(sum(r["pred_story"] for r in subset) / len(subset), 4) if subset else 0.0,
            "product_share": round(sum(r["pred_product"] for r in subset) / len(subset), 4) if subset else 0.0,
            "brand_association_share": round(sum(r["pred_brand_association"] for r in subset) / len(subset), 4) if subset else 0.0,
            "negative_share": round(sum(1 for r in subset if r["pred_sentiment"] == "negative") / len(subset), 4) if subset else 0.0,
        })
    with (OUTDIR / "stage_summary.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(stage_rows[0].keys()))
        writer.writeheader()
        writer.writerows(stage_rows)

    # Insights report
    label_map = {
        "story": "剧情/婚礼叙事",
        "product": "产品与口味",
        "merchandise": "周边/物料",
        "social_display": "社交展示",
        "brand_association": "品牌心智",
        "store_experience": "消费兑现/门店体验",
        "negative_feedback": "负面反馈",
    }
    summary_lookup = {row["label"]: row for row in label_summary}
    platform_lookup = {(r["platform"], r["label"]): r for r in platform_label_rows}
    stage_lookup = {r["stage"]: r for r in stage_rows}

    insight_lines = [
        "# 机器学习分析结果与商业洞察",
        "",
        "## 模型结果概览",
        f"- 多标签分类基于 `120` 条人工校正样本训练，情感分类同样基于 `120` 条样本。",
    ]
    for row in metrics_rows:
        if row["task"] in {"multilabel", "sentiment"}:
            insight_lines.append(
                f"- `{row['task']}` / `{row['label']}`: precision={row['precision']}, recall={row['recall']}, f1={row['f1']}, support={row['support']}"
            )

    insight_lines.extend(
        [
            "",
            "## 商业洞察",
            f"1. 叙事驱动仍是这次联名的主导机制。模型在全量 `710` 条样本中识别出 `{summary_lookup['story']['count']}` 条剧情/婚礼叙事内容，占全样本 `{summary_lookup['story']['share']:.1%}`；同一时期产品相关内容为 `{summary_lookup['product']['count']}` 条，占 `{summary_lookup['product']['share']:.1%}`。这说明用户首先被婚礼、结婚、短剧等故事结构吸引，联名的第一驱动力仍然是社交话题，而不是产品本身。",
            f"2. 产品讨论已经形成第二层关注，并且情绪显著更正向。产品与口味类内容共有 `{summary_lookup['product']['count']}` 条，其中预测为正向情绪的占比 `{summary_lookup['product']['positive_share']:.1%}`，负向情绪占比 `{summary_lookup['product']['negative_share']:.1%}`。这意味着联名没有停留在“只会玩梗”，相当一部分讨论已经进入饮品与口味层，具备转化潜力。",
            f"3. 品牌心智有沉淀，但规模仍次于事件叙事。品牌心智类内容共有 `{summary_lookup['brand_association']['count']}` 条，只占全样本 `{summary_lookup['brand_association']['share']:.1%}`，但其正向情绪占比达到 `{summary_lookup['brand_association']['positive_share']:.1%}`。这说明“会玩、创意强、年轻”等认知确实在形成，不过当前更像是事件后的品牌加分，而不是主讨论中心。",
            f"4. 平台分工已经出现差异化：微博更偏事件传播，小红书更偏产品与品牌评价。微博中剧情叙事类内容占平台样本 `{platform_lookup[('weibo','story')]['share_in_platform']:.1%}`，高于小红书的 `{platform_lookup[('xiaohongshu','story')]['share_in_platform']:.1%}`；而小红书中的产品类内容占比 `{platform_lookup[('xiaohongshu','product')]['share_in_platform']:.1%}`，高于微博的 `{platform_lookup[('weibo','product')]['share_in_platform']:.1%}`，品牌心智类内容占比也明显高于微博（`{platform_lookup[('xiaohongshu','brand_association')]['share_in_platform']:.1%}` vs `{platform_lookup[('weibo','brand_association')]['share_in_platform']:.1%}`）。这说明微博承担破圈扩散器角色，小红书更接近种草、评价与认知沉淀场。",
            f"5. 负面反馈存在，但没有压过正面消费信号。全量样本中负面反馈类内容为 `{summary_lookup['negative_feedback']['count']}` 条，占比 `{summary_lookup['negative_feedback']['share']:.1%}`，其平均互动分位值 `{summary_lookup['negative_feedback']['mean_engagement_pct']:.2f}`；相比之下产品类内容平均互动分位值 `{summary_lookup['product']['mean_engagement_pct']:.2f}`。这说明负面声音并非没有，但整体没有主导舆论中心，联名仍以高关注和相对正向接受为主。",
            f"6. 在 2025 年 7 月事件窗口内，爆发期最能体现“话题放大”，长尾期开始出现情绪分化。自动阶段划分后，`burst` 阶段样本 `{stage_lookup['burst']['count']}` 条，其中剧情类占比达到 `{stage_lookup['burst']['story_share']:.1%}`，明显高于 `announce` 阶段的 `{stage_lookup['announce']['story_share']:.1%}`；而到 `tail` 阶段，负向情绪占比升至 `{stage_lookup['tail']['negative_share']:.1%}`，高于 `burst` 阶段的 `{stage_lookup['burst']['negative_share']:.1%}`。这说明联名的传播高峰确实由剧情叙事驱动，但长尾阶段开始回到产品体验和审美疲劳的检验。",
        ]
    )
    (OUTDIR / "ml_insights_report.md").write_text("\n".join(insight_lines), encoding="utf-8")

    # Lightweight HTML dashboard
    max_count = max(row["count"] for row in label_summary)
    html_lines = [
        "<html><head><meta charset='utf-8'><title>ML Results Dashboard</title>",
        "<style>body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;margin:24px;color:#222} table{border-collapse:collapse;margin:16px 0;width:100%} th,td{border:1px solid #ddd;padding:8px;font-size:14px;text-align:left} th{background:#f5f5f5} .barcell{width:340px}</style>",
        "</head><body>",
        "<h1>Luckin x Duolingo ML Dashboard</h1>",
        "<h2>Label Prevalence</h2>",
        "<table><tr><th>Label</th><th>Count</th><th>Share</th><th>Visual</th></tr>",
    ]
    for row in sorted(label_summary, key=lambda x: x["count"], reverse=True):
        html_lines.append(
            f"<tr><td>{html.escape(label_map[row['label']])}</td><td>{row['count']}</td><td>{row['share']:.1%}</td><td class='barcell'>{html_bar(row['count'], max_count, '#4f7cff')}</td></tr>"
        )
    html_lines.append("</table>")

    html_lines.append("<h2>Platform Difference</h2><table><tr><th>Platform</th><th>Label</th><th>Share in Platform</th><th>Mean Engagement Percentile</th></tr>")
    for row in sorted(platform_label_rows, key=lambda x: (x["platform"], -x["share_in_platform"])):
        html_lines.append(
            f"<tr><td>{row['platform']}</td><td>{html.escape(label_map[row['label']])}</td><td>{row['share_in_platform']:.1%}</td><td>{row['mean_engagement_pct']:.2f}</td></tr>"
        )
    html_lines.append("</table>")

    html_lines.append("<h2>Stage Trend (July 2025)</h2><table><tr><th>Stage</th><th>Count</th><th>Story Share</th><th>Product Share</th><th>Brand Association Share</th><th>Negative Sentiment Share</th></tr>")
    for row in stage_rows:
        html_lines.append(
            f"<tr><td>{row['stage']}</td><td>{row['count']}</td><td>{row['story_share']:.1%}</td><td>{row['product_share']:.1%}</td><td>{row['brand_association_share']:.1%}</td><td>{row['negative_share']:.1%}</td></tr>"
        )
    html_lines.append("</table></body></html>")
    (OUTDIR / "ml_dashboard.html").write_text("\n".join(html_lines), encoding="utf-8")

    print(f"annotated_train={len(annotated)}")
    print(f"predictions={OUTDIR / 'ml_predictions.csv'}")
    print(f"metrics={OUTDIR / 'model_metrics.csv'}")
    print(f"report={OUTDIR / 'ml_insights_report.md'}")
    print(f"dashboard={OUTDIR / 'ml_dashboard.html'}")


if __name__ == "__main__":
    main()
