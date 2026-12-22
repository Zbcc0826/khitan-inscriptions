"""Learn pixels -> distributional embedding, with or without the target Han types."""

from collections import defaultdict
from time import monotonic

import numpy as np
import torch
from hanbench import G, group, stats, unit
from hanc import D
from hancontext import features, texts_zh
from hanhold import lose
from hanlarge import LTEST, bigrows
from hantrain import Han, augment, embed, init, norm, tens
from hmap import topl, writeout
from scipy.linalg import eigh
from torch import nn
from torch.nn import functional as F


class ReadContext(nn.Module):
    def __init__(self, n):
        super().__init__()
        self.vision = Han(n)
        self.project = nn.Linear(192, 128, bias=False)

    def forward(self, x):
        return norm(self.project(self.vision(x)))


def project(x, fit):
    # Learn text axes on training rows only. Contexts themselves need not be held out.
    cross = (x @ x[fit].T).toarray()
    v, u = eigh(cross[fit], subset_by_index=[len(fit) - 128, len(fit) - 1])
    basis = unit(cross @ (u / np.sqrt(np.maximum(v, 1.0e-8))))
    return torch.tensor(basis, dtype=torch.float32)


def train(x, images, fit, title, iters=3600, bs=112):
    init()
    t0 = monotonic()
    # Start from scratch; no warm start on target forms, even for the OCR loss.
    bank = project(x, fit)
    text = bank[fit].T.contiguous()
    model = ReadContext(len(fit))
    opt = torch.optim.AdamW(model.parameters(), lr=0.003, weight_decay=0.02)
    sched = torch.optim.lr_scheduler.OneCycleLR(
        opt, max_lr=0.003, total_steps=iters, pct_start=0.09, div_factor=6, final_div_factor=25
    )
    for i in range(iters):
        y = np.random.randint(0, len(fit), bs)
        a = images[np.random.randint(0, 3, bs), fit[y]]
        ix = np.flatnonzero(a.max((1, 2)) == 0)
        if len(ix):
            a[ix] = images[1, fit[y[ix]]]
        b = tens(np.stack([augment(t, min(1, 0.63 + i * 0.001)) for t in a]))
        y = torch.from_numpy(y)
        opt.zero_grad(set_to_none=True)
        v = model.vision(b)
        pred = norm(model.project(v)) @ text
        ocr = v @ norm(model.vision.cls).T
        loss = F.cross_entropy(pred * 32, y) + 0.35 * F.cross_entropy(ocr * 34, y)
        loss.backward()
        opt.step()
        sched.step()
        if (i + 1) % 300 == 0:
            print(
                title,
                i + 1,
                round(loss.item(), 4),
                round(float((pred.detach().argmax(1) == y).float().mean()), 3),
                round(monotonic() - t0, 1),
                flush=True,
            )
    torch.save(
        {"params": model.state_dict(), "bank": bank, "fit": torch.as_tensor(fit)},
        D / ("project_" + title + ".pt"),
    )
    return model.eval(), bank.numpy()


def tasks(zh, valid):
    hist = np.load(D / "historical.npz")
    obs = hist["chs"]
    counts = set(obs)
    z = bigrows()
    groups = defaultdict(list)
    for ident, label in LTEST.items():
        jj = [j for j, t in enumerate(z) if str(ident) == t["old"] and t["grade"] == "E"]
        if jj and label in counts and label in zh and valid[zh.index(label)]:
            groups[label].append(jj)
    answers = {k: G[k][1] for k in "SL"}
    answers["Z"] = "".join(groups)
    held = set("".join(answers.values()))
    extra = sorted(set(ch for ch in counts if ch in zh and valid[zh.index(ch)]) - held)
    answers["H"] = "".join(sorted(np.random.default_rng(7319).choice(extra, 48, replace=False)))
    answers["C"] = "".join(sorted(held.intersection(counts)))
    assert all(ch in zh and valid[zh.index(ch)] for y in answers.values() for ch in y)

    def probe(model):
        src = np.load(D / "hv.npz")
        for k in "SL":
            q = unit(np.mean([embed(model, a) for a in src[k + "img"]], axis=0))
            yield k, group(q, k)
        rub = embed(model, np.load(D / "kls.npz")["ink"])
        yield (
            "Z",
            unit(
                np.array(
                    [np.mean([unit(rub[jj].mean(0)) for jj in ls], axis=0) for ls in groups.values()]
                )
            ),
        )
        han = unit(np.mean([embed(model, b) for b in hist["imgs"]], axis=0))
        for k in "HC":
            yield k, unit(np.stack([han[obs == ch].mean(0) for ch in answers[k]]))

    return answers, probe


def run(reuse=False):
    raw = np.load(D / "zhtrain.npz")
    zh = "".join(raw["chars"].tolist())
    x, ct = features(texts_zh(), [[ch] for ch in zh])
    valid = ct > 0
    ans, predict = tasks(zh, valid)
    held = set("".join(ans.values()))
    print("excluded from both losses", len(held), "".join(sorted(held)), ans, flush=True)
    assert len(held) == len(set(ans["S"] + ans["L"] + ans["Z"])) + 48
    out = []
    summary = []
    for title in ("held", "seen"):
        fit = np.flatnonzero(valid & np.array([ch not in held or title == "seen" for ch in zh]))
        if reuse:
            ck = torch.load(D / ("project_" + title + ".pt"), weights_only=True, map_location="cpu")
            model = ReadContext(len(fit))
            assert np.array_equal(fit, ck["fit"].numpy())
            model.load_state_dict(ck["params"])
            model.eval()
            bank = ck["bank"].numpy()
        else:
            model, bank = train(x, raw["images"], fit, title)
        for key, query in predict(model):
            truth = ans[key]
            idx = np.array([zh.index(ch) for ch in truth])
            assert not set(idx).intersection(fit) if title == "held" else set(idx).issubset(fit)
            y = bank[idx]
            closed = query @ y.T
            rr = lose(closed).diagonal()
            d = stats(closed, key + " " + title)
            w = query @ bank[valid].T
            a = lose(w)[np.arange(len(truth)), np.cumsum(valid)[idx] - 1]
            summary.append(
                dict(
                    task=key,
                    mode=title,
                    fit=len(fit),
                    **d,
                    open_n=int(valid.sum()),
                    open_first=int(sum(a == 1)),
                    open_5=int(sum(a <= 5)),
                    open_median=float(np.median(a)),
                )
            )
            for j, ch in enumerate(truth):
                out.append(
                    dict(
                        task=key,
                        mode=title,
                        answer=ch,
                        rank=float(rr[j]),
                        first=truth[closed[j].argmax()],
                        open_rank=float(a[j]),
                        open_first5=topl(w[j], np.array(list(zh))[valid]),
                    )
                )
        writeout("learn.tsv", out)
        writeout("learn_statistics.tsv", summary)


if __name__ == "__main__":
    import sys

    run("reuse" in sys.argv)
