"""Distill a ranking signal from Jev decisions. Keep rank.json outside the repo.
Use numpy==2.5.5 and scikit-learn==1.7.2. Train once before starting Laya.
"""
import argparse
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import GroupShuffleSplit
from sklearn.svm import LinearSVC

from classify import batches, encode


def train(root):
    texts, flags = [], []
    for folder in sorted((root / "results").iterdir()):
        paths = {}
        for p in folder.glob("*.json.gz"):
            with gzip.open(p) as stream:
                data = json.load(stream)
            if data["model"] == "jev-1.13.0":
                paths[int(p.name[:6])] = data
        if not paths:
            continue
        for i, batch in enumerate(batches(root / "shards" / (folder.name + ".tsv.gz"))):
            if i > max(paths):
                break
            if i not in paths:
                continue
            if paths[i]["sha256"] != encode(batch)[1]:
                raise ValueError(f"Source mismatch in {folder.name} batch {i}")
            for (code, _), row in zip(paths[i]["decisions"], batch, strict=True):
                texts.append(row[-1])
                flags.append(int(code != "other"))
    y = np.array(flags)
    groups = [hashlib.sha256(x.encode()).digest() for x in texts]
    split = GroupShuffleSplit(n_splits=1, test_size=.2, random_state=23)
    tr, te = next(split.split(texts, y, groups))
    # IDF uses all texts. The grouped split withholds labels only.
    vectorizer = TfidfVectorizer(token_pattern=r"[a-z]{2,}", min_df=5, binary=True)
    x = vectorizer.fit_transform(texts)
    m = LinearSVC(class_weight="balanced", random_state=2).fit(x[tr], y[tr])
    scores = m.decision_function(x[te])
    keep = scores >= -0.7
    print("Jev positives retained", y[te][keep].sum(), "of", sum(y[te]),
          "flagged", sum(keep), "of", len(te))
    w = vectorizer.idf_ * m.coef_[0]
    vocab = dict(zip(vectorizer.get_feature_names_out(), zip(w, vectorizer.idf_ ** 2)))
    output = json.dumps(dict(vocab=vocab, bias=m.intercept_[0]))
    target = root / "rank.json"
    if target.exists() and target.read_text() != output:
        raise RuntimeError("Refusing to replace a different ranker")
    target.write_text(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    train(parser.parse_args().root)
