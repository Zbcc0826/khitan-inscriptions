"""Train a visual encoder on augmented printed Chinese glyphs only."""

import random
import sys
import time

import cv2 as c
import numpy as np
import torch
import torch.nn.functional as F
from fontTools.ttLib import TTFont
from hanc import D, R
from hanlex import getcn, labelzh
from PIL import Image, ImageDraw, ImageFont
from torch import nn

c.setNumThreads(1)
torch.set_num_threads(3)
seed = 7319


def init():
    torch.manual_seed(seed)
    random.seed(seed)
    np.random.seed(seed)


def canon(a, n=40, margin=3, floor=55, aspect=0.74):
    a = np.uint8(a)
    x, y, w, h = c.boundingRect((a >= floor).astype("uint8"))
    b = np.zeros((n, n), "uint8")
    if w < 1 or h < 1:
        return b
    h2, w2 = [max(1, round((n - margin * 2) * (l / max(h, w)) ** aspect)) for l in (h, w)]
    i, j = (n - h2) // 2, (n - w2) // 2
    b[i : i + h2, j : j + w2] = c.resize(a[y : y + h, x : x + w], (w2, h2), interpolation=c.INTER_AREA)
    return b


def render(fn, chars, n=40, ind=0):
    tt = TTFont(fn, fontNumber=ind, lazy=True)
    f = ImageFont.truetype(str(fn), 98, index=ind, layout_engine=ImageFont.Layout.BASIC)
    mask = tt.getBestCmap()
    out = []
    for ch in chars:
        if ord(ch) not in mask:
            out.append(np.zeros((n, n), "uint8"))
            continue
        a = Image.new("L", (186, 186), 0)
        ImageDraw.Draw(a).text((93, 85), ch, font=f, anchor="mm", fill=255)
        out.append(canon(np.asarray(a), n))
    return np.stack(out)


def prepare():
    add = "後幾盧閣爲為諸聊皆誰西北東南上下古今夏春秋冬禮親親師穴政碑陰陽喪族姓名妻子弟季叔伯哀悼嗚呼妃翁妣考社忠孝閏兄哭龍牛虎蛇兔馬羊猴雞犬狗豬亥申戌猿佛全冰耶律蕭報承文記夫母女七八九十三四六五二一白赤黃青黑天王國帝后京府官事朔日月時年山水地金木土火行玉圭比字書畫人十百千萬父生孫南北亡及於熙遼子寅卯丑辰未酉午巳太祖皇諱封神軍大城都將堂郡門公令主妻臣聖風廟志墓葬德家在至故祔之始元初正遠始谷名善稱邑王大都監顯亦身氣成典先老終子孫克壽嗚于塵開"
    syms = "".join(sorted(set(labelzh(getcn())) | set(add)))
    print("Classes", len(syms))
    files = ["WenKaiTC.ttf", "hanSerif.otf", "hanSans.otf"]
    arr = np.stack([render(R / f, syms) for f in files])
    print("fonts", arr.shape, np.sum(arr.max((2, 3)) == 0, axis=1), flush=True)
    np.savez_compressed(D / "zhtrain.npz", chars=np.array(list(syms)), images=arr)


def norm(a):
    return F.normalize(a, dim=1, eps=1e-5)


class Han(nn.Module):
    def __init__(self, n, d=192):
        super().__init__()

        def layer(inc, out, k=3, s=1):
            return nn.Sequential(
                nn.Conv2d(inc, out, k, s, k // 2, bias=False), nn.BatchNorm2d(out), nn.SiLU()
            )

        self.conv = nn.Sequential(
            layer(1, 16, 5, 2),
            layer(16, 20, 3),
            layer(20, 36, 3, 2),
            layer(36, 40),
            layer(40, 64, 3, 2),
            layer(64, 72),
        )
        self.desc = nn.Sequential(
            nn.Flatten(), nn.Dropout(0.09), nn.Linear(72 * 25, d, bias=False), nn.BatchNorm1d(d)
        )
        self.cls = nn.Parameter(torch.randn(n, d) * 0.035)

    def forward(self, x):
        return norm(self.desc(self.conv(x)))

    def scores(self, x):
        return self(x) @ norm(self.cls).T


def augment(a, frac=1.0):
    u = random.uniform
    size = 40
    m = c.getRotationMatrix2D((19.5, 19.5), u(-5, 5) * frac, u(1 - 0.09 * frac, 1 + 0.045 * frac))
    m[0, 1] += u(-0.11, 0.11) * frac
    m[1, 0] += u(-0.064, 0.064) * frac
    m[0, 0] += u(-0.085, 0.075) * frac
    m[1, 1] += u(-0.085, 0.075) * frac
    m[:, 2] += (19.5 - m[:, :2].sum(1) * 19.5 - m[:, 2]) + np.array([u(-1.7, 1.7), u(-1.6, 1.6)]) * frac
    b = c.warpAffine(a, m, (size, size))
    if random.random() < 0.45:
        r = random.choice([-1, 1])
        k = c.dilate if r > 0 else c.erode
        b = c.addWeighted(b, 0.52, k(b, np.ones((2, 2), np.uint8)), 0.48, 0)
    if random.random() < 0.51:
        b = c.GaussianBlur(b, (3, 3), u(0.35, 0.82))
    if random.random() < 0.29 * frac:
        x = random.randrange(4, 34)
        y = random.randrange(3, 34)
        b[y : y + random.randint(1, 6), x : x + random.randint(2, 8)] = random.choice([0, 0, 0, 160])
    if random.random() < 0.30 * frac:
        mask = np.random.randint(0, 256, b.shape, dtype="uint8")
        b[mask < 6] = 200
        b[mask > 251] = 0
    return b


def tens(a):
    return torch.from_numpy(a[:, None]).float() / 255


def train(iters=4800, bs=112):
    init()
    inp = np.load(D / "zhtrain.npz")
    imgs = inp["images"]
    syms = "".join(inp["chars"].tolist())
    count = imgs.shape[1]
    net = Han(count)
    opt = torch.optim.AdamW(net.parameters(), lr=0.003, weight_decay=0.02)
    lr = torch.optim.lr_scheduler.OneCycleLR(
        opt, max_lr=0.003, total_steps=iters, pct_start=0.09, div_factor=6, final_div_factor=25
    )
    base = time.time()
    ok = 0
    for i in range(iters):
        ys = np.random.randint(0, count, bs)
        fs = np.random.randint(0, 3, bs)
        a = imgs[fs, ys]
        miss = np.nonzero(a.max((1, 2)) == 0)[0]
        if len(miss):
            a[miss] = imgs[1, ys[miss]]
        b = np.stack([augment(t, min(1, 0.63 + i * 0.001)) for t in a])
        x = tens(b)
        y = torch.from_numpy(ys)
        opt.zero_grad(set_to_none=True)
        out = net.scores(x)
        logits = 34.0 * out
        loss = F.cross_entropy(logits, y)
        loss.backward()
        opt.step()
        lr.step()
        ok += float((out.detach().argmax(1) == y).float().sum())
        if (i + 1) % 100 == 0:
            print(
                i + 1,
                round(loss.item(), 3),
                round(ok / (100 * bs), 3),
                round(time.time() - base, 1),
                flush=True,
            )
            ok = 0.0
        if (i + 1) % 500 == 0 or i + 1 == iters:
            p = D / "htrain.pt.tmp"
            torch.save(dict(weights=net.state_dict(), symbols=syms, it=i + 1), p)
            p.replace(D / "htrain.pt")


def load():
    z = torch.load(D / "htrain.pt", map_location="cpu", weights_only=True)
    net = Han(len(z["symbols"]))
    net.load_state_dict(z["weights"])
    net.eval()
    return z["symbols"], net


def embed(net, arr):
    with torch.no_grad():
        return np.concatenate([net(tens(arr[i : i + 128])).numpy() for i in range(0, len(arr), 128)])


if __name__ == "__main__":
    if "prepare" in sys.argv:
        prepare()
    if "train" in sys.argv:
        train()
