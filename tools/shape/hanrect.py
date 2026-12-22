"""Register cells in the Chinese Daozong and Xuanyi rubbings."""

import cv2 as c
import numpy as np
from hanc import D, V, page
from PIL import Image, ImageDraw


def grid(n):
    if n == "D":
        nc, nr = 36, 37
        corners = [(7456, 368), (910, 287), (7379, 6871), (902, 6786)]
    else:
        nc, nr = 34, 32
        corners = [(6774, 478), (265, 577), (6938, 6895), (444, 6981)]
    co = np.array(corners).reshape(2, 2, 2)
    mi, mj = np.meshgrid(np.linspace(0, 1, nr), np.linspace(0, 1, nc))
    return np.einsum("abi,abj,ijc->abc", np.dstack((1 - mi, mi)), np.dstack((1 - mj, mj)), co)


def reg(n, grid0, repeat=7):
    a = page(n)
    g = grid0.copy()
    mask = np.maximum(a.astype("float32") - 101, 0)
    mask = np.minimum(mask, 70) / 70.0
    # local ink density, smooth to estimate trajectories of columns and rows
    for k in (0, 1):
        step = np.mean(np.abs(np.diff(grid0[:, :, k], axis=k)))
        rcv = mask if k == 0 else mask.T
        prof = c.boxFilter(rcv, -1, (1, 600 if k == 0 else 712))
        base = grid0[:, :, k]
        b = g[:, :, k]
        for it in range(repeat):
            t = (g[:, :, 1 - k] + 0.5).astype(int)
            lim = step * (0.68 if it < 2 else 0.53)
            z = np.arange(-int(lim), int(lim) + 1)[None, None, :]
            x = np.rint(b[:, :, None] + z).astype(int)
            p = prof[t[:, :, None], x]
            ph = z * (2 * np.pi / step)
            w = np.where(np.abs(z) < step * 0.49, 1.0, 0.0) * p
            if it < 2:
                w *= np.exp(-0.12 * (z / (step * 0.4)) ** 2)
            ww = np.sum(w, 2)
            off = np.sum(w * np.exp(1j * ph), 2) / (ww + 0.1)
            amp = np.clip((np.abs(off) - 0.04) / 0.15, 0, 1) * np.clip(ww / 9.0, 0, 1)
            delta = np.angle(off) * step / (2 * np.pi)
            if it < 2:
                delta = np.clip(delta, -45, 45)

            # average across neighboring cells
            def soft(q):
                ks = (9, 7) if k == 0 else (5, 11)
                sx = 1.75 if k == 0 else 1.24
                sy = 1.05 if k == 0 else 2.05
                return c.GaussianBlur(q, ks, sx, sigmaY=sy, borderType=c.BORDER_REPLICATE)

            err = soft(amp * (b - base + delta)) / (soft(amp) + 0.015)
            b[:] = base + err
        print(
            n,
            k,
            "step",
            round(step, 1),
            "pitch",
            np.percentile(np.abs(np.diff(b, axis=k)), [0, 50, 100]).round(1),
            "adjust",
            np.percentile(b - base, [0, 50, 100]).round(1),
            "noise",
            np.percentile(np.abs(delta[amp > 0.6]), [50, 90]).round(1),
        )
    return g


def boxes(n, g):
    # centers, allowing for drift of baselines
    x, y = np.moveaxis(g, 2, 0)
    u = np.concatenate(
        [x[:1] - (x[1:2] - x[:1]) / 2, (x[:-1] + x[1:]) / 2, x[-1:] + (x[-1:] - x[-2:-1]) / 2], 0
    )
    v = np.concatenate(
        [
            y[:, :1] - (y[:, 1:2] - y[:, :1]) / 2,
            (y[:, :-1] + y[:, 1:]) / 2,
            y[:, -1:] + (y[:, -1:] - y[:, -2:-1]) / 2,
        ],
        1,
    )
    return np.rint(np.stack([u[1:, :], v[:, :-1], u[:-1, :], v[:, 1:]], 2)).astype("int32")


def imagegrid(n, b, w=36, inv=True):
    a = page(n)
    im = np.empty((b.shape[0], b.shape[1], w, w), "uint8")
    for j in range(len(b)):
        for k, box in enumerate(b[j]):
            x, y, u, v = box
            im[j, k] = c.resize(a[y:v, x:u], (w, w), interpolation=c.INTER_AREA)
    if inv:
        return (255 - np.clip((im.astype(np.float32) - 49) * 1.86, 0, 255)).astype("uint8")
    return im


def contact(tiles, n, gap=1, cols=None, p=0):
    cols = cols or len(tiles)
    m = tiles[p : p + cols]
    r, h, w = m.shape[1:]
    a = Image.new("L", ((w + gap) * len(m), r * (h + gap) + 16), 194)
    d = ImageDraw.Draw(a)
    for i, t in enumerate(m):
        x = (len(m) - 1 - i) * (w + gap)
        d.text((x + 2, 0), str(i + p + 1), fill=19)
        for j, im in enumerate(t):
            a.paste(Image.fromarray(im), (x, 16 + j * (h + gap)))
    a.save(V / (n + ".png"))


def gen(n):
    g = reg(n, grid(n))
    b = boxes(n, g)
    np.save(D / f"{n}_boxes.npy", b)
    ts = imagegrid(n, b, 27)
    contact(ts, n + "Grid")


if __name__ == "__main__":
    for n in "DX":
        gen(n)
