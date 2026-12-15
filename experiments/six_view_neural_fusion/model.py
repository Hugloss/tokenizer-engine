"""Experiment-local NumPy trainable multi-branch MLP and linear control.

No labels embedded; no package import, model downloads, or saved weights.
"""
from dataclasses import dataclass
import numpy as np


def softmax(logits):
    shifted = logits - np.max(logits, axis=1, keepdims=True)
    exp = np.exp(shifted)
    return exp / np.sum(exp, axis=1, keepdims=True)


def nll(probs, y):
    return float(-np.log(np.clip(probs[np.arange(len(y)), y], 1e-15, 1)).mean())


class Network:
    def __init__(self, dims, classes, seed, *, linear=False, width=12, fusion=24):
        self.dims = tuple(dims)
        self.classes = classes
        self.linear = linear
        self.width = width
        self.fusion = fusion
        rng = np.random.default_rng(seed)
        self.params = {}
        def dense(name, a, b, scale):
            self.params[name+"W"] = rng.normal(0.0, np.sqrt(scale/a), (a, b))
            self.params[name+"b"] = np.zeros(b)
        if linear:
            dense("out", sum(dims), classes, 1.0)
        else:
            for i, d in enumerate(dims):
                dense(f"v{i}", d, width, 2.0)
            dense("fusion", len(dims)*width, fusion, 2.0)
            dense("out", fusion, classes, 1.0)

    def _masked(self, x, mask):
        return tuple(a if enabled else np.zeros_like(a) for a, enabled in zip(x, mask))

    def forward(self, x, mask):
        x = self._masked(x, mask)
        p = self.params
        if self.linear:
            merged = np.concatenate(x, axis=1)
            probs = softmax(merged @ p["outW"] + p["outb"])
            return probs, (merged,)
        pre = [a @ p[f"v{i}W"] + p[f"v{i}b"] for i, a in enumerate(x)]
        merged = np.concatenate([np.maximum(h, 0) for h in pre], axis=1)
        f = merged @ p["fusionW"] + p["fusionb"]
        hidden = np.maximum(f, 0)
        probs = softmax(hidden @ p["outW"] + p["outb"])
        return probs, (x, pre, merged, f, hidden)

    def loss_grad(self, x, y, mask, l2=0.0001):
        probs, cache = self.forward(x, mask)
        p = self.params
        loss = nll(probs, y) + 0.5*l2*sum(float(np.sum(v*v)) for k, v in p.items() if k.endswith("W"))
        d = probs.copy()
        d[np.arange(len(y)), y] -= 1
        d /= len(y)
        grad = {}
        def back(name, inputs, delta):
            grad[name+"W"] = inputs.T @ delta + l2*p[name+"W"]
            grad[name+"b"] = delta.sum(axis=0)
            return delta @ p[name+"W"].T
        if self.linear:
            back("out", cache[0], d)
        else:
            inputs, pre, merged, f, hidden = cache
            df = back("out", hidden, d) * (f > 0)
            dh = back("fusion", merged, df)
            for i, (a, h) in enumerate(zip(inputs, pre)):
                delta = dh[:, i*self.width:(i+1)*self.width] * (h > 0)
                back(f"v{i}", a, delta)
        return loss, grad

    def probabilities(self, x, mask):
        return self.forward(x, mask)[0]

    def parameter_count(self, mask):
        total = sum(v.size for v in self.params.values())
        if self.linear:
            inactive = sum(d*self.classes for d, yes in zip(self.dims, mask) if not yes)
        else:
            inactive = sum(d*self.width + self.width + self.width*self.fusion
                           for d, yes in zip(self.dims, mask) if not yes)
        return total, total-inactive


@dataclass(frozen=True)
class FitResult:
    best_epoch: int
    dev_loss: float
    train_loss: float
    stored_parameters: int
    active_parameters: int
    probabilities: np.ndarray


def fit(train_x, train_y, dev_x, dev_y, test_x, dims, classes, seed, mask,
        *, linear=False, epochs=120, lr=0.02, l2=0.0001):
    """Fixed full-batch Adam; choose checkpoint on DEV NLL, never TEST."""
    net = Network(dims, classes, seed, linear=linear)
    p = net.params
    m = {k: np.zeros_like(v) for k, v in p.items()}
    v = {k: np.zeros_like(a) for k, a in p.items()}
    best, best_epoch, best_params = float("inf"), 0, None
    for step in range(1, epochs+1):
        loss, grad = net.loss_grad(train_x, train_y, mask, l2)
        if not np.isfinite(loss) or any(not np.isfinite(g).all() for g in grad.values()):
            raise ValueError("nonfinite training loss/gradient")
        for k in p:
            m[k] = .9*m[k] + .1*grad[k]
            v[k] = .999*v[k] + .001*grad[k]*grad[k]
            p[k] -= lr*(m[k]/(1-.9**step))/(np.sqrt(v[k]/(1-.999**step))+1e-8)
        dev = nll(net.probabilities(dev_x, mask), dev_y)
        if dev < best:
            best, best_epoch = dev, step
            best_params = {k: a.copy() for k, a in p.items()}
    if best_params is None:
        raise ValueError("no finite development checkpoint")
    net.params = best_params
    total, active = net.parameter_count(mask)
    return FitResult(best_epoch, best, nll(net.probabilities(train_x, mask), train_y),
                     total, active, net.probabilities(test_x, mask))
