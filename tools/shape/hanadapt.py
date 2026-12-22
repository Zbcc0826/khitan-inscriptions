"""Optional font-to-rubbing adaptation. Only D or X is a held-out evaluation."""

import time

import numpy as np
import torch
import torch.nn.functional as F
from hanc import D
from hantrain import augment, embed, init, load, norm, tens


def cr():
    syms, net = load()
    vp = np.load(D / "historical.npz")
    loc, gt, img = vp["loc"], vp["chs"], vp["imgs"]
    char = np.array([syms.find(t) for t in gt])
    return syms, net, loc, gt, img, char


def adapt(which, n=700):
    init()
    syms, net, loc, gt, img, char = cr()
    msk = np.array([s[0] in which for s in loc])
    tr = np.where(msk & (char >= 0))[0]
    te = np.where(~msk)[0]
    zi = np.load(D / "zhtrain.npz")["images"]
    opt = torch.optim.AdamW(net.parameters(), lr=0.0006, weight_decay=0.01)
    sch = torch.optim.lr_scheduler.OneCycleLR(
        opt, max_lr=0.0007, total_steps=n, pct_start=0.08, div_factor=5, final_div_factor=20
    )
    t0 = time.time()

    def acc(i):
        net.eval()
        if len(te):
            with torch.no_grad():
                e = embed(net, np.concatenate(img[:, te], 0)).reshape(2, len(te), -1)
                p = e.mean(0) @ norm(net.cls.detach()).numpy().T
                r = (p > p[np.arange(len(te)), char[te]][:, None]).sum(1) + 1
                r[char[te] < 0] = 30000.0
                new = ~np.isin(char[te], char[tr])
                print(
                    which,
                    i,
                    "all",
                    len(r),
                    *[int((r <= x).sum()) for x in (1, 5, 10, 50)],
                    "unique test",
                    int(new.sum()),
                    int((r[new] == 1).sum()),
                    "overlap",
                    int((r[~new] == 1).sum()),
                    "s",
                    round(time.time() - t0, 2),
                    flush=True,
                )
        else:
            print(which, i, time.time() - t0, flush=True)
        net.train()

    acc(0)
    for i in range(n):
        a = np.random.choice(tr, 56)
        b = np.random.randint(0, len(syms), 40)
        zh = zi[np.random.randint(0, 3, 40), b]
        rub = img[np.random.randint(0, 2, 56), a]
        x = tens(np.stack([augment(q, 0.87) for q in np.concatenate([rub, zh])]))
        y = torch.from_numpy(np.concatenate([char[a], b]))
        opt.zero_grad(set_to_none=True)
        out = net.scores(x)
        loss = F.cross_entropy(out * 30, y)
        loss.backward()
        opt.step()
        sch.step()
        if (i + 1) % 175 == 0:
            acc(i + 1)
    torch.save(dict(weights=net.state_dict(), symbols=syms, it=n), D / ("htrain" + which + ".pt"))


def altload(which):
    syms, net = load()
    net.load_state_dict(
        torch.load(D / ("htrain" + which + ".pt"), map_location="cpu", weights_only=True)["weights"]
    )
    net.eval()
    return syms, net


if __name__ == "__main__":
    for which in ("D", "X", "DX"):
        adapt(which)
