"""Builds every table and figure of the report from the results CSV files.
Usage: python analysis.py      (writes report/figures/*.png and report/data.json)"""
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
EXACT = ["brute_force", "backtracking", "divide_conquer", "dynamic_programming", "dp_numpy"]
ALL = EXACT[:3] + ["greedy"] + EXACT[3:]
COLORS = {"brute_force": "#d62728", "backtracking": "#ff7f0e", "divide_conquer": "#2ca02c",
          "greedy": "#9467bd", "dynamic_programming": "#1f77b4", "dp_numpy": "#17becf"}
DATASETS = [("easy", "results_easy.csv", "strong", "Easy"),
            ("medium", "results_medium.csv", "strong", "Medium"),
            ("hard", "results_hard_strong.csv", "strong", "Hard - strongly correlated (v = w + 1000)"),
            ("hard", "results_hard_subset.csv", "subset", "Hard - subset-sum (v = w)")]


def load(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def lp_bound(w, v, W):
    """Fractional (LP relaxation) optimum: an upper bound on OPT."""
    tot, cap = 0.0, W
    for i in sorted(range(len(w)), key=lambda i: v[i] / w[i], reverse=True):
        if w[i] <= cap:
            cap -= w[i]; tot += v[i]
        else:
            tot += v[i] * cap / w[i]; break
    return tot


data = {"tables": {}, "largest": {}, "verify": {}, "gap": {}, "fits": {}, "mem": {}}

for level, path, ht, title in DATASETS:
    if not os.path.exists(path):
        continue
    key = level if level != "hard" else f"hard_{ht}"
    rows = load(path)
    ns = sorted({int(r["n"]) for r in rows})
    algos = [a for a in ALL if any(r["algorithm"] == a for r in rows)]

    # ---- table: mean [min, max] time per (algo, n) ----
    table = {}
    mem = {}
    for a in algos:
        for n in ns:
            g = [r for r in rows if r["algorithm"] == a and int(r["n"]) == n]
            ok = [float(r["time_s"]) for r in g if r["status"] == "OK"]
            bad = [r["status"] for r in g if r["status"] != "OK"]
            if not g:
                cell = None
            elif bad:
                cell = {"status": bad[0], "ok": len(ok)}
            else:
                cell = {"status": "OK", "mean": st.mean(ok), "min": min(ok), "max": max(ok)}
                pm = [float(r["peak_mem_mb"]) for r in g if r["peak_mem_mb"]]
                mem[f"{a}|{n}"] = max(pm) if pm else None
            table[f"{a}|{n}"] = cell
    data["tables"][key] = {"ns": ns, "algos": algos, "cells": table, "title": title,
                           "W": {n: st.mean(int(r["W"]) for r in rows if int(r["n"]) == n) for n in ns}}
    data["mem"][key] = mem
    data["largest"][key] = {a: max([n for n in ns if (table.get(f"{a}|{n}") or {}).get("status") == "OK"], default=None)
                            for a in algos}

    # ---- verification: all exact algos agree per instance ----
    agree = mism = 0
    unverified = 0
    for n in ns:
        for s in {r["seed"] for r in rows}:
            vals = {r["algorithm"]: int(r["best_value"]) for r in rows
                    if int(r["n"]) == n and r["seed"] == s and r["status"] == "OK" and r["algorithm"] in EXACT}
            if len(vals) >= 2:
                if len(set(vals.values())) == 1: agree += 1
                else: mism += 1
    unverified = sum(1 for r in rows if r["status"] == "OK" and r["verified"] != "True")
    data["verify"][key] = {"agree": agree, "mismatch": mism, "unverified": unverified,
                           "ok_runs": sum(r["status"] == "OK" for r in rows)}

    # ---- greedy gap ----
    gaps = {}
    for n in ns:
        exact_gaps, bound_gaps = [], []
        for s in sorted({int(r["seed"]) for r in rows}):
            gr = [r for r in rows if r["algorithm"] == "greedy" and int(r["n"]) == n and int(r["seed"]) == s and r["status"] == "OK"]
            if not gr: continue
            g = int(gr[0]["best_value"])
            ex = [int(r["best_value"]) for r in rows if r["algorithm"] in EXACT and int(r["n"]) == n
                  and int(r["seed"]) == s and r["status"] == "OK"]
            if ex:
                exact_gaps.append((max(ex) - g) / max(ex) * 100)
            else:
                w, v, W = generate(n, level, s, ht)
                ub = lp_bound(w, v, W)
                bound_gaps.append((ub - g) / ub * 100)
        gaps[n] = {"exact": exact_gaps, "bound": bound_gaps}
    data["gap"][key] = gaps

    # ---- runtime vs n plot ----
    fig, ax = plt.subplots(figsize=(7.5, 4.3))
    for a in algos:
        xs, ys, lo, hi = [], [], [], []
        for n in ns:
            c = table.get(f"{a}|{n}")
            if c and c["status"] == "OK":
                xs.append(n); ys.append(c["mean"]); lo.append(c["mean"] - c["min"]); hi.append(c["max"] - c["mean"])
        fails = [(n, table[f"{a}|{n}"]["status"]) for n in ns
                 if (table.get(f"{a}|{n}") or {}).get("status") not in (None, "OK")]
        lab = a + (f"  ({fails[0][1]} from n={fails[0][0]})" if fails else "")
        if xs:
            ax.errorbar(xs, ys, yerr=[lo, hi], marker="o", capsize=3, label=lab, color=COLORS[a])
        else:
            ax.plot([], [], marker="x", ls="none", color=COLORS[a], label=lab)
    ax.set_yscale("log"); ax.set_xlabel("n (number of items)"); ax.set_ylabel("time (s, log scale)")
    ax.set_title(f"Runtime vs n - {title}", fontsize=10); ax.grid(True, which="both", alpha=.3)
    ax.legend(fontsize=7, loc="best")
    fig.tight_layout(); fig.savefig(f"{OUT}/runtime_{key}.png", dpi=150); plt.close(fig)

# ---- growth fit (easy + medium): log2(time) = a*n + b ----
fit_rows = {}
for a in ["brute_force", "backtracking", "divide_conquer", "dynamic_programming", "greedy"]:
    pts = []
    for key in ("easy", "medium"):
        t = data["tables"].get(key)
        if not t: continue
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
        llslope = sum((x - mlx) * (y - mly) for x, y in zip(lx, ly)) / sum((x - mlx) ** 2 for x in lx)
        fit_rows[a] = {"pts": pts, "log2_slope": slope, "base": 2 ** slope, "loglog_slope": llslope,
                       "c": 2 ** (my - slope * mx)}
data["fits"] = fit_rows

fig, ax = plt.subplots(figsize=(7.5, 4.3))
for a in ["brute_force", "backtracking", "divide_conquer"]:
    f = fit_rows.get(a)
    if not f: continue
    xs = [p[0] for p in f["pts"]]; ys = [p[1] for p in f["pts"]]
    ax.scatter(xs, ys, color=COLORS[a], label=f"{a} measured")
    xx = list(range(min(xs), max(xs) + 1))
    ax.plot(xx, [f["c"] * f["base"] ** x for x in xx], "--", color=COLORS[a],
            label=f"fit  {f['c']:.1e} * {f['base']:.3f}^n")
ax.set_yscale("log"); ax.set_xlabel("n"); ax.set_ylabel("time (s, log)"); ax.grid(True, which="both", alpha=.3)
ax.set_title("Empirical growth of the exponential algorithms (easy + medium)", fontsize=10)
ax.legend(fontsize=7); fig.tight_layout(); fig.savefig(f"{OUT}/growth_fit.png", dpi=150); plt.close(fig)

# ---- greedy gap plot ----
fig, ax = plt.subplots(figsize=(7.5, 4.3))
for (key, mk) in [("easy", "o"), ("medium", "s"), ("hard_strong", "^"), ("hard_subset", "v")]:
    gp = data["gap"].get(key)
    if not gp: continue
    xs, ys, kinds = [], [], []
    for n, g in sorted(gp.items()):
        vals = g["exact"] or g["bound"]
        if vals:
            xs.append(n); ys.append(st.mean(vals)); kinds.append("exact" if g["exact"] else "bound")
    ax.plot(xs, ys, marker=mk, label=key.replace("_", " "))
    for x, y, k in zip(xs, ys, kinds):
        if k == "bound":
            ax.annotate("UB", (x, y), fontsize=6, xytext=(3, 3), textcoords="offset points")
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("n (log)"); ax.set_ylabel("mean gap % (log)")
ax.set_title("Greedy optimality gap vs n  (UB = upper bound using LP relaxation)", fontsize=10)
ax.grid(True, which="both", alpha=.3); ax.legend(fontsize=8)
fig.tight_layout(); fig.savefig(f"{OUT}/greedy_gap.png", dpi=150); plt.close(fig)

# ---- DP vs W ----
if os.path.exists("results_dp_vs_W.csv"):
    rows = load("results_dp_vs_W.csv")
    fig, ax = plt.subplots(figsize=(7.5, 4.3))
    dvw = {}
    for a in ["dynamic_programming", "dp_numpy"]:
        Ks = sorted({int(r["K"]) for r in rows})
        xs, ys = [], []
        for K in Ks:
            g = [r for r in rows if r["algorithm"] == a and int(r["K"]) == K]
            ok = [float(r["time_s"]) for r in g if r["status"] == "OK"]
            Wm = st.mean(int(r["W"]) for r in g)
            st_ = "OK" if len(ok) == len(g) else next(r["status"] for r in g if r["status"] != "OK")
            dvw[f"{a}|{K}"] = {"W": Wm, "mean": st.mean(ok) if ok and st_ == "OK" else None, "status": st_,
                               "mem": max([float(r["peak_mem_mb"]) for r in g if r["peak_mem_mb"]], default=None)}
            if st_ == "OK":
                xs.append(Wm); ys.append(st.mean(ok))
        ax.plot(xs, ys, marker="o", label=a, color=COLORS[a])
    ax.set_xscale("log"); ax.set_yscale("log"); ax.grid(True, which="both", alpha=.3)
    ax.set_xlabel("capacity W (log)"); ax.set_ylabel("time (s, log)")
    ax.set_title("DP runtime vs W at fixed n = 50 (slope 1 on log-log = linear in W)", fontsize=10)
    ax.legend(fontsize=8); fig.tight_layout(); fig.savefig(f"{OUT}/dp_vs_W.png", dpi=150); plt.close(fig)
    data["dp_vs_W"] = dvw

with open("report/data.json", "w") as f:
    json.dump(data, f, indent=1, default=str)
print("figures:", sorted(os.listdir(OUT)))
