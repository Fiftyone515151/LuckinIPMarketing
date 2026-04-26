#!/usr/bin/env python3
import csv
import re
from collections import Counter
from pathlib import Path

import jieba
import numpy as np


ROOT = Path("/Users/mac/Desktop/luckin")
INPUT = ROOT / "data" / "processed" / "master_cleaned.csv"
OUTDIR = ROOT / "data" / "processed" / "ml"

STOPWORDS = {
    "这个", "真的", "感觉", "哈哈哈", "然后", "非常", "有点", "还是", "就是",
    "一个", "我们", "你们", "他们", "自己", "一下", "可以", "现在", "这次",
    "因为", "什么", "怎么", "没有", "不是", "那个", "已经", "还有", "一下子",
    "全文", "微博", "小红书", "宝宝", "哈哈", "一下下",
}


def make_text(row):
    title = (row.get("title") or "").strip()
    content = (row.get("content") or "").strip()
    return f"{title} {content}".strip()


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
        if not w or len(w) == 1:
            continue
        if w in STOPWORDS:
            continue
        words.append(w)
    return words


def build_vocab(tokenized_docs, min_df=3, max_features=2000):
    doc_freq = Counter()
    for tokens in tokenized_docs:
        doc_freq.update(set(tokens))
    items = [(token, df) for token, df in doc_freq.items() if df >= min_df]
    items.sort(key=lambda x: (-x[1], x[0]))
    vocab = [token for token, _ in items[:max_features]]
    return {token: idx for idx, token in enumerate(vocab)}


def build_tfidf_matrix(tokenized_docs, vocab):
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

    idf = np.log((1 + n_docs) / (1 + df)) + 1.0
    matrix = tf * idf
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    matrix = matrix / norms
    return matrix


def run_kmeans(matrix, n_clusters=8, n_iter=30, random_state=42):
    rng = np.random.default_rng(random_state)
    centroids = matrix[rng.choice(matrix.shape[0], n_clusters, replace=False)].copy()

    for _ in range(n_iter):
        distances = ((matrix[:, None, :] - centroids[None, :, :]) ** 2).sum(axis=2)
        labels = distances.argmin(axis=1)
        new_centroids = np.zeros_like(centroids)
        for k in range(n_clusters):
            members = matrix[labels == k]
            if len(members) == 0:
                new_centroids[k] = matrix[rng.integers(0, matrix.shape[0])]
            else:
                new_centroids[k] = members.mean(axis=0)
        shift = np.abs(new_centroids - centroids).sum()
        centroids = new_centroids
        if shift < 1e-6:
            break
    distances = ((matrix[:, None, :] - centroids[None, :, :]) ** 2).sum(axis=2)
    labels = distances.argmin(axis=1)
    return labels, centroids


def top_terms(matrix, labels, vocab_inv, topn=12):
    result = {}
    for cluster_id in sorted(set(labels)):
        idxs = np.where(labels == cluster_id)[0]
        if len(idxs) == 0:
            result[cluster_id] = []
            continue
        scores = matrix[idxs].sum(axis=0)
        top_idx = np.argsort(scores)[::-1][:topn]
        result[cluster_id] = [vocab_inv[i] for i in top_idx if scores[i] > 0]
    return result


def main():
    OUTDIR.mkdir(parents=True, exist_ok=True)
    with INPUT.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))

    docs = [make_text(r) for r in rows]
    tokenized_docs = [tokenize(doc) for doc in docs]
    vocab = build_vocab(tokenized_docs, min_df=3, max_features=2000)
    vocab_inv = {idx: token for token, idx in vocab.items()}
    matrix = build_tfidf_matrix(tokenized_docs, vocab)

    n_clusters = 8
    labels, _ = run_kmeans(matrix, n_clusters=n_clusters, n_iter=40, random_state=42)
    cluster_terms = top_terms(matrix, labels, vocab_inv, topn=12)

    detail_fields = ["post_id", "platform", "date", "cluster_id", "cluster_terms", "text"]
    with (OUTDIR / "clustered_texts.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=detail_fields)
        writer.writeheader()
        for idx, row in enumerate(rows):
            writer.writerow(
                {
                    "post_id": row.get("link") or f"{row.get('platform','unk')}_{idx}",
                    "platform": row["platform"],
                    "date": row["date"],
                    "cluster_id": int(labels[idx]),
                    "cluster_terms": ";".join(cluster_terms[int(labels[idx])]),
                    "text": docs[idx],
                }
            )

    summary_fields = ["cluster_id", "size", "top_terms", "top_platform", "example_text"]
    with (OUTDIR / "cluster_summary.csv").open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=summary_fields)
        writer.writeheader()
        for cluster_id in sorted(cluster_terms):
            idxs = [i for i, c in enumerate(labels) if c == cluster_id]
            platform_counter = Counter(rows[i]["platform"] for i in idxs)
            example = docs[idxs[0]][:180] if idxs else ""
            writer.writerow(
                {
                    "cluster_id": cluster_id,
                    "size": len(idxs),
                    "top_terms": ";".join(cluster_terms[cluster_id]),
                    "top_platform": platform_counter.most_common(1)[0][0] if platform_counter else "",
                    "example_text": example,
                }
            )

    print(f"rows={len(rows)}")
    print(f"clusters={n_clusters}")
    print(f"clustered={OUTDIR / 'clustered_texts.csv'}")
    print(f"summary={OUTDIR / 'cluster_summary.csv'}")


if __name__ == "__main__":
    main()
