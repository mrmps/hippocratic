"""Fit an order-symmetric matcher to sampled training triples, then calibrate on cal."""

from functools import lru_cache
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "artifacts/pair/logit.npz"


def agreement(x):
    """Cosine agreement of the target against each of its two references."""
    flat = x.reshape(len(x), 3, -1)
    norms = np.sqrt(np.einsum("bci,bci->bc", flat, flat))
    inner = np.einsum("bi,bci->bc", flat[:, 0], flat[:, 1:])
    return inner / np.maximum(norms[:, :1] * norms[:, 1:], 1e-8)


def blur(x):
    for axis in (2, 3):
        pad = [(0, 0)] * 4
        pad[axis] = (1, 1)
        padded = np.pad(x, pad)
        x = 0.25 * (
            padded.take(range(x.shape[axis]), axis=axis)
            + 2 * x
            + padded.take(range(2, x.shape[axis] + 2), axis=axis)
        )
    return x


def differences(batch):
    if batch.ndim != 4 or batch.shape[1:] != (3, 20, 88) or batch.dtype != np.uint8:
        raise ValueError("Expected uint8 [N,3,20,88] image triples")
    x = batch.astype(np.float32) / 255
    features = []
    for level in range(3):
        if level:
            x = blur(x)
        features.append(agreement(x))
        for axis in (2, 3):
            features.append(agreement(x.sum(axis=axis)))
            features.append(agreement(np.diff(x, axis=axis)))
        # Estimate small translation tolerance without wrapping edge pixels.
        if level == 1:
            target = np.pad(x[:, 0], ((0, 0), (1, 1), (1, 1)))
            options = x[:, 1:]
            scale = np.sqrt(
                np.einsum("bhw,bhw->b", x[:, 0], x[:, 0])[:, None]
                * np.einsum("bchw,bchw->bc", options, options)
            )
            best = np.zeros_like(scale)
            for i in range(3):
                for j in range(3):
                    score = np.einsum(
                        "bhw,bchw->bc", target[:, i : i + 20, j : j + 88], options
                    )
                    best = np.maximum(best, score)
            features.append(best / np.maximum(scale, 1e-8))
        # Local residuals give small punctuation a voice in long fields.
        unit = x / np.maximum(x.max(axis=(2, 3), keepdims=True), 1e-8)
        residual = np.abs(unit[:, :1] - unit[:, 1:])
        features.append(-residual.max(axis=(2, 3)))
        features.append(-residual.mean(axis=2).max(axis=2))
        features.append(-residual.mean(axis=3).max(axis=2))
    out = np.stack([f[:, 0] - f[:, 1] for f in features], axis=1)
    out[~batch[:, 0].any(axis=(1, 2))] = 0
    return out.astype(np.float64)


def features(batch):
    return np.concatenate(
        [differences(batch[i : i + 256]) for i in range(0, len(batch), 256)]
    )


@lru_cache(maxsize=1)
def weights():
    with np.load(MODEL) as model:
        return model["weights"]


def infer(batch):
    if not len(batch):
        return np.empty(0)
    logits = features(batch) @ weights()
    return np.exp(-np.logaddexp(0, -logits))


def main():
    from scipy.optimize import minimize, minimize_scalar
    from scipy.special import expit

    rng = np.random.default_rng(917)
    with np.load(ROOT / "dist/pair/data.npz") as data:
        train = data["train"]
        train = train[rng.choice(len(train), min(3000, len(train)), replace=False)]
        cal = data["cal"]
    x = features(train)
    # Scaling without subtracting a mean preserves the zero intercept.
    scale = np.maximum(np.sqrt(np.mean(x * x, axis=0)), 1e-6)
    x /= scale

    def objective(w):
        # Every training margin is correct minus foil. Reversing both the
        # order and the label would contribute the identical logistic loss.
        margin = x @ w
        return (
            np.logaddexp(0, -margin).sum() + 0.5 * (w @ w),
            w - x.T @ expit(-margin),
        )

    result = minimize(objective, np.zeros(x.shape[1]), jac=True, method="L-BFGS-B")
    if not result.success:
        raise RuntimeError(result.message)
    raw = result.x / scale
    logits = features(cal) @ raw
    fit = minimize_scalar(
        lambda s: np.logaddexp(0, -s * logits).mean(), method="bounded", bounds=(0, 10)
    )
    if not fit.success:
        raise RuntimeError(fit.message)
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    np.savez(MODEL, weights=raw * fit.x, inverse_temperature=fit.x)
    print(
        f"Train {len(train)}, calibration {len(cal)}, inverse temperature {fit.x:.4g}, "
        f"calibration log loss {fit.fun:.5f}, Brier {np.mean(expit(-fit.x * logits) ** 2):.5f}"
    )


if __name__ == "__main__":
    main()
