"""Builds every table and figure of the report from results.csv (+ results_dp_vs_W.csv).
Usage: python analysis.py   -> report/figures/*.png and report/data.json"""
import csv
import json
import math
import os
import statistics as st

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from generator import generate

OUT = "report/figures"
os.makedirs(OUT, exist_ok=True)
EXACT = ["brute_force", "backtracking", "divide_conquer", "dynamic_prog", "dynamic_prog_items"]
ALL = ["brute_force", "backtracking", "divide_conquer", "greedy", "greedy_best_item",
       "dynamic_prog", "dynamic_prog_items"]
COLORS = {"brute_force": "#d62728", "backtracking": "#ff7f0e", "divide_conquer": "#2ca02c",
          "greedy": "#9467bd", "greedy_best_item": "#e377c2", "dynamic_prog": "#1f77b4",
          "dynamic_prog_items": "#17becf"}
KEYS = [("easy", "easy", "", "Easy"), ("medium", "medium", "", "Medium"),
        ("hard_strong", "hard", "strong", "Hard – strongly correlated (v = w + 1000)"),
        ("hard_subset", "hard", "subset", "Hard – subset-sum (v = w)")]


def load(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def lp_bound(w, v, W):
    """Fractional (LP relaxation) optimum: an upper bound on OPT."""
    tot, cap = 0.0, W
    for i in sorted(range(len(w)), key=lambda i: v[i] / w[i], reverse=True):
        if w[i] <= cap:
            cap -= w[i]
            tot += v[i]
        else:
            tot += v[i] * cap / w[i]
            break
    return tot


ALLROWS = load("results.csv")
data = {"tables": {}, "largest": {}, "verify": {}, "gap": {}, "fits": {}, "mem": {},
        "variant": {}, "abs_gap": {}}

for key, level, ht, title in KEYS:
    rows = [r for r in ALLROWS if r["level"] == level and (r.get("hard_type") or "") == ht]
    if not rows:
        continue
    ns = sorted({int(r["n"]) for r in rows})
    seeds = [1, 2, 3, 4, 5]
    algos = list(ALL)
    by = {(r["algorithm"], int(r["n"]), int(r["seed"])): r for r in rows}

    table, mem = {}, {}
    for a in algos:
        for n in ns:
            g = [by[(a, n, s)] for s in seeds if (a, n, s) in by]
            ok = [float(r["time_s"]) for r in g if r["status"] == "OK"]
            bad = [r["status"] for r in g if r["status"] != "OK"]
            if not g:
                cell = {"status": "PENDING"}
            elif bad:
                cell = {"status": bad[0], "ok": len(ok)}
            elif len(g) < len(seeds):                 # benchmark still running
                cell = {"status": "PENDING", "ok": len(ok)}
            else:
                cell = {"status": "OK", "mean": st.mean(ok), "min": min(ok), "max": max(ok)}
                pm = [float(r["peak_mem_mb"]) for r in g if r["peak_mem_mb"]]
                mem[f"{a}|{n}"] = max(pm) if pm else None
            table[f"{a}|{n}"] = cell
    import config
    ns = config.BENCH_NS[level]
    data["tables"][key] = {"ns": ns, "algos": algos, "cells": table, "title": title,
                           "W": {n: st.mean(generate(n, level, s_, ht or "strong")[2] for s_ in seeds) for n in ns}}
    data["mem"][key] = mem
    data.setdefault("pending", {})[key] = {a: any((table.get(f"{a}|{n}") or {}).get("status") == "PENDING" for n in ns)
                                         for a in algos}
    data["largest"][key] = {a: max([n for n in ns if (table.get(f"{a}|{n}") or {}).get("status") == "OK"],
                                   default=None) for a in algos}

    # verification: exact algorithms agree on every instance where >= 2 finished
    agree = mism = 0
    for n in ns:
        for s in seeds:
            vals = {a: int(by[(a, n, s)]["best_value"]) for a in EXACT
                    if (a, n, s) in by and by[(a, n, s)]["status"] == "OK"}
            if len(vals) >= 2:
                if len(set(vals.values())) == 1:
                    agree += 1
                else:
                    mism += 1
    oks = [r for r in rows if r["status"] == "OK"]
    data["verify"][key] = {"agree": agree, "mismatch": mism, "ok_runs": len(oks),
                           "failed": sum(r["verified"] == "False" for r in oks),
                           "value_only": sum(r["verified"] == "value-only" for r in oks)}

    # greedy gap, and does greedy_best_item change anything?
    gaps, absg, changed, total = {}, {}, 0, 0
    for n in ns:
        ex_g, ub_g, ab = [], [], []
        for s in seeds:
            g = by.get(("greedy", n, s))
            b = by.get(("greedy_best_item", n, s))
            if g and b and g["status"] == b["status"] == "OK":
                total += 1
                changed += int(b["best_value"]) != int(g["best_value"])
            if not g or g["status"] != "OK":
                continue
            gv = int(g["best_value"])
            ex = [int(by[(a, n, s)]["best_value"]) for a in EXACT
                  if (a, n, s) in by and by[(a, n, s)]["status"] == "OK"]
            if ex:
                opt = max(ex)
                ex_g.append((opt - gv) / opt * 100)
                ab.append(opt - gv)
            else:
                w, v, W = generate(n, level, s, ht or "strong")
                ub = lp_bound(w, v, W)
                ub_g.append((ub - gv) / ub * 100)
        gaps[n] = {"exact": ex_g, "bound": ub_g}
        absg[n] = ab
    data["gap"][key] = gaps
    data["abs_gap"][key] = absg
    data["variant"][key] = {"changed": changed, "total": total}

    # runtime vs n plot
    fig, ax = plt.subplots(figsize=(7.4, 4.0))
    for a in algos:
        xs, ys, lo, hi = [], [], [], []
        for n in ns:
            c = table.get(f"{a}|{n}")
            if c and c["status"] == "OK":
                xs.append(n); ys.append(c["mean"])
                lo.append(c["mean"] - c["min"]); hi.append(c["max"] - c["mean"])
        fails = [(n, table[f"{a}|{n}"]["status"]) for n in ns
                 if (table.get(f"{a}|{n}") or {}).get("status") not in (None, "OK")]
        lab = a + (f"  ({fails[0][1]} from n={fails[0][0]})" if fails else "")
        if xs:
            ax.errorbar(xs, ys, yerr=[lo, hi], marker="o", capsize=3, label=lab, color=COLORS[a])
        else:
            ax.plot([], [], marker="x", ls="none", color=COLORS[a], label=lab)
    ax.axhline(1800, color="k", ls=":", lw=1)
    ax.text(ns[0], 1800 * 1.3, "30 min limit", fontsize=7)
    if any(c and c.get("status") == "OK" for c in table.values()):
        ax.set_yscale("log")
    ax.set_xlabel("n (number of items)"); ax.set_ylabel("time (s, log scale)")
    ax.set_title(f"Runtime vs n – {title}", fontsize=10); ax.grid(True, which="both", alpha=.3)
    ax.legend(fontsize=6.5, loc="best")
    fig.tight_layout(); fig.savefig(f"{OUT}/runtime_{key}.png", dpi=150); plt.close(fig)

# growth fits on Easy + Medium: log2(time) = a*n + b, and log-log slopes
fits = {}
for a in ALL:
    pts = []
    for key in ("easy", "medium"):
        t = data["tables"].get(key)
        if not t:
            continue
        for n in t["ns"]:
            c = t["cells"].get(f"{a}|{n}")
            if c and c["status"] == "OK" and c["mean"] > 0:
                pts.append((n, c["mean"]))
    if len(pts) >= 3:
        xs = [p[0] for p in pts]; ys = [math.log2(p[1]) for p in pts]
        mx, my = st.mean(xs), st.mean(ys)
        slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
        lx = [math.log(x) for x in xs]; ly = [math.log(p[1]) for p in pts]
        mlx, mly = st.mean(lx), st.mean(ly)
        ll = sum((x - mlx) * (y - mly) for x, y in zip(lx, ly)) / sum((x - mlx) ** 2 for x in lx)
        fits[a] = {"pts": pts, "base": 2 ** slope, "c": 2 ** (my - slope * mx), "loglog": ll}
data["fits"] = fits

fig, ax = plt.subplots(figsize=(7.4, 3.8))
for a in ["brute_force", "backtracking", "divide_conquer"]:
    f = fits.get(a)
    if not f:
        continue
    xs = [p[0] for p in f["pts"]]; ys = [p[1] for p in f["pts"]]
    ax.scatter(xs, ys, color=COLORS[a], label=f"{a} measured")
    xx = list(range(min(xs), max(xs) + 1))
    ax.plot(xx, [f["c"] * f["base"] ** x for x in xx], "--", color=COLORS[a],
            label=f"fit {f['c']:.1e}·{f['base']:.3f}^n")
ax.set_yscale("log"); ax.set_xlabel("n"); ax.set_ylabel("time (s, log)"); ax.grid(True, which="both", alpha=.3)
ax.set_title("Empirical growth of the exponential algorithms (Easy + Medium)", fontsize=10)
ax.legend(fontsize=7); fig.tight_layout(); fig.savefig(f"{OUT}/growth_fit.png", dpi=150); plt.close(fig)

# greedy gap vs n per level
fig, ax = plt.subplots(figsize=(7.4, 3.8))
for key, mk in (("easy", "o"), ("medium", "s"), ("hard_strong", "^"), ("hard_subset", "v")):
    gp = data["gap"].get(key)
    if not gp:
        continue
    xs, ys, kinds = [], [], []
    for n, g in sorted(gp.items()):
        vals = g["exact"] or g["bound"]
        if vals and st.mean(vals) > 0:
            xs.append(n); ys.append(st.mean(vals)); kinds.append(bool(g["exact"]))
    ax.plot(xs, ys, marker=mk, label=key.replace("_", " "))
    for x, y, ex in zip(xs, ys, kinds):
        if not ex:
            ax.annotate("UB", (x, y), fontsize=6, xytext=(3, 3), textcoords="offset points")
if any(l.get_xdata().size for l in ax.get_lines()):
    ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("n (log)"); ax.set_ylabel("mean gap % (log)")
ax.set_title("Greedy optimality gap vs n (UB = upper bound from the LP relaxation)", fontsize=10)
ax.grid(True, which="both", alpha=.3); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(f"{OUT}/greedy_gap.png", dpi=150); plt.close(fig)

# DP runtime vs W at fixed n
if os.path.exists("results_dp_vs_W.csv"):
    rows = load("results_dp_vs_W.csv")
    fig, ax = plt.subplots(figsize=(7.4, 3.8))
    dvw = {}
    for a in ["dynamic_prog", "dynamic_prog_items"]:
        xs, ys = [], []
        for K in sorted({int(r["K"]) for r in rows}):
            g = [r for r in rows if r["algorithm"] == a and int(r["K"]) == K]
            if not g:
                continue
            ok = [float(r["time_s"]) for r in g if r["status"] == "OK"]
            stt = "OK" if len(ok) == len(g) else next(r["status"] for r in g if r["status"] != "OK")
            Wm = st.mean(int(r["W"]) for r in g)
            dvw[f"{a}|{K}"] = {"W": Wm, "mean": st.mean(ok) if stt == "OK" else None, "status": stt,
                               "mem": max([float(r["peak_mem_mb"]) for r in g if r["peak_mem_mb"]], default=None)}
            if stt == "OK":
                xs.append(Wm); ys.append(st.mean(ok))
        ax.plot(xs, ys, marker="o", label=a, color=COLORS[a])
    if any(l.get_xdata().size for l in ax.get_lines()):
        ax.set_xscale("log"); ax.set_yscale("log")
    ax.grid(True, which="both", alpha=.3)
    ax.set_xlabel("capacity W (log)"); ax.set_ylabel("time (s, log)")
    ax.set_title("DP runtime vs W at fixed n = 50 (slope 1 on log-log = time ∝ W)", fontsize=10)
    ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(f"{OUT}/dp_vs_W.png", dpi=150); plt.close(fig)
    data["dp_vs_W"] = dvw

with open("report/data.json", "w") as f:
    json.dump(data, f, indent=1, default=str)
print("figures:", sorted(os.listdir(OUT)))
