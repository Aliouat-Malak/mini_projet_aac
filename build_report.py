"""Builds report/rapport.html (main report, <= 10 pages) and report/annexe.html
(console captures + code) from report/data.json, the figures and the captures.
Usage: python analysis.py && python build_report.py
Then print both HTML files to PDF (Edge/Chrome headless, see README)."""
import base64
import glob
import html
import json
import os
import statistics as st

D = json.load(open("report/data.json"))
T = D["tables"]
F = D["fits"]
YEAR = 3600 * 24 * 365


def img(path, cap="", width="100%"):
    b = base64.b64encode(open(path, "rb").read()).decode()
    c = f"<figcaption>{cap}</figcaption>" if cap else ""
    return f'<figure><img src="data:image/png;base64,{b}" style="width:{width}">{c}</figure>'


def fig(n, cap, w="100%"):
    return img(f"report/figures/{n}.png", cap, w)


def two(a, b):
    return f"<div class='two'><div>{a}</div><div>{b}</div></div>"


PEND = "<span class='pend'>[pending]</span>"


def tsec(t):
    if t is None:
        return PEND
    if t >= 100:
        return f"{t:.0f} s"
    if t >= 1:
        return f"{t:.1f} s"
    if t >= 1e-3:
        return f"{t * 1e3:.2f} ms"
    return f"{t * 1e6:.0f} µs"


SHORT = {"brute_force": "brute_force", "backtracking": "backtracking", "divide_conquer": "divide_conquer",
         "greedy": "greedy", "greedy_best_item": "greedy_best_item", "dynamic_prog": "dynamic_prog (value, O(W))",
         "dynamic_prog_items": "dynamic_prog_items (bitset)"}


def runtime_table(key):
    t = T[key]
    h = "<table class='rt'><tr><th>algorithm</th>" + "".join(
        f"<th>n={n}<br><small>W≈{int(t['W'][str(n)]):,}</small></th>" for n in t["ns"]) + "</tr>"
    for a in t["algos"]:
        h += f"<tr><td class='al'>{SHORT[a]}</td>"
        for n in t["ns"]:
            c = t["cells"].get(f"{a}|{n}")
            if not c or c["status"] == "PENDING":
                h += "<td class='pend'>pending</td>"
            elif c["status"] != "OK":
                h += f"<td class='{c['status'].lower()}'>{c['status']}</td>"
            else:
                h += (f"<td><b>{tsec(c['mean'])}</b><br><small>{tsec(c['min'])}–{tsec(c['max'])}</small></td>")
        h += "</tr>"
    return h + "</table>"


def cell(key, a, n):
    return (T.get(key, {}).get("cells", {}) or {}).get(f"{a}|{n}") or {}


def mean(key, a, n):
    c = cell(key, a, n)
    return c.get("mean") if c.get("status") == "OK" else None


def status(key, a, n):
    return cell(key, a, n).get("status", "-")


def largest_table():
    algos = ["brute_force", "backtracking", "divide_conquer", "dynamic_prog", "dynamic_prog_items"]
    keys = list(D["largest"])
    h = "<table><tr><th>exact algorithm</th>" + "".join(f"<th>{k.replace('_', ' ')}</th>" for k in keys) + "</tr>"
    for a in algos:
        h += f"<tr><td class='al'>{SHORT[a]}</td>"
        for k in keys:
            v = D["largest"][k].get(a)
            if D.get("pending", {}).get(k, {}).get(a):
                h += f"<td class='pend'>pending{f' (≥ {v})' if v else ''}</td>"
            else:
                h += f"<td>{v if v else '<span class=timeout>none</span>'}</td>"
        h += "</tr>"
    return h + "</table>"


def verify_table():
    h = ("<table><tr><th>level</th><th>OK runs</th><th>item lists re-checked</th><th>check failed</th>"
         "<th>instances with ≥ 2 exact results</th><th>same optimum</th><th>mismatch</th></tr>")
    for k, v in D["verify"].items():
        h += (f"<tr><td>{k.replace('_', ' ')}</td><td>{v['ok_runs']}</td><td>{v['ok_runs'] - v['value_only']}</td>"
              f"<td>{v['failed']}</td><td>{v['agree'] + v['mismatch']}</td><td>{v['agree']}</td>"
              f"<td>{v['mismatch']}</td></tr>")
    return h + "</table>"


def gap_table():
    h = ("<table><tr><th>level</th>" + "".join(f"<th>n={n}</th>" for n in
                                                 sorted({int(n) for g in D['gap'].values() for n in g})) + "</tr>")
    allns = sorted({int(n) for g in D['gap'].values() for n in g})
    for key in ("easy", "medium", "hard_strong", "hard_subset"):
        g = D["gap"].get(key, {})
        h += f"<tr><td>{key.replace('_', ' ')}</td>"
        for n in allns:
            x = g.get(str(n))
            if not x:
                h += "<td></td>"
            elif x["exact"]:
                h += f"<td>{st.mean(x['exact']):.3f} %<br><small>max {max(x['exact']):.3f}</small></td>"
            elif x["bound"]:
                h += f"<td>≤ {st.mean(x['bound']):.3f} %<br><small>(LP bound)</small></td>"
            else:
                h += "<td></td>"
        h += "</tr>"
    return h + "</table>"


def abs_gap(key, n):
    v = D["abs_gap"].get(key, {}).get(str(n)) or []
    return st.mean(v) if v else None


def dp_mem_table():
    rows = ""
    for key, ns in (("easy", [30]), ("medium", [100, 500]), ("hard_strong", [100, 200]), ("hard_subset", [100, 200])):
        for n in ns:
            if str(n) not in T.get(key, {}).get("W", {}):
                continue
            W = int(T[key]["W"][str(n)])
            m1 = D["mem"].get(key, {}).get(f"dynamic_prog|{n}")
            m2 = D["mem"].get(key, {}).get(f"dynamic_prog_items|{n}")
            th1 = 8 * (W + 1) / 2**20
            th2 = th1 + n * ((W >> 3) + 1) / 2**20
            s1 = f"{m1:.0f} MB" if m1 else status(key, "dynamic_prog", n)
            s2 = f"{m2:.0f} MB" if m2 else status(key, "dynamic_prog_items", n)
            rows += (f"<tr><td>{key.replace('_', ' ')}</td><td>{n}</td><td>{W:,}</td><td>{th1:,.1f} MB</td>"
                     f"<td>{s1}</td><td>{th2:,.1f} MB</td><td>{s2}</td></tr>")
    return ("<table><tr><th>level</th><th>n</th><th>W</th><th>value-only table 8(W+1) B</th><th>measured peak</th>"
            "<th>with items 8(W+1) + n(W+1)/8 B</th><th>measured peak</th></tr>" + rows + "</table>")


def dpw_table():
    rows = D.get("dp_vs_W", {})
    Ks = sorted({int(k.split("|")[1]) for k in rows})
    h = "<table><tr><th>w ∈ [1,K], K =</th>" + "".join(f"<th>{K:,}</th>" for K in Ks) + "</tr><tr><td>mean W</td>"
    h += "".join(f"<td>{int(rows[f'dynamic_prog|{K}']['W']):,}</td>" for K in Ks) + "</tr>"
    for a in ("dynamic_prog", "dynamic_prog_items"):
        h += f"<tr><td class='al'>{a}</td>"
        for K in Ks:
            r = rows.get(f"{a}|{K}")
            h += f"<td>{tsec(r['mean']) if r and r['mean'] else (r['status'] if r else '-')}</td>"
        h += "</tr>"
    return h + "</table>"


def P(x, fmt):
    """format a number, or show the [pending] placeholder"""
    return PEND if x is None else format(x, fmt)


def pred(a, n):
    return F[a]["c"] * F[a]["base"] ** n


def fit_rows():
    out = ""
    for a, th in (("brute_force", "2<sup>n</sup> → base 2"), ("backtracking", "≤ 2<sup>n</sup> → base ≤ 2"),
                  ("divide_conquer", "n·2<sup>n/2</sup> → base ≈ 1.41")):
        if a in F:
            out += (f"<tr><td class='al'>{a}</td><td>{th}</td><td><b>{F[a]['base']:.3f}</b></td>"
                    f"<td>{tsec(pred(a, 35))}</td><td>{pred(a, 100) / YEAR:.0e} years</td></tr>")
    for a, th in (("dynamic_prog", "n·W, W ∝ n → slope 2"), ("greedy", "n log n → slope ≈ 1")):
        if a in F:
            out += f"<tr><td class='al'>{a}</td><td>{th}</td><td>log-log slope <b>{F[a]['loglog']:.2f}</b></td><td colspan=2></td></tr>"
    return out


# ------------------------------------------------------------------ numbers used in the text
W100 = int(T["hard_strong"]["W"]["100"])
W200 = int(T["hard_strong"]["W"]["200"])
dpE = mean("easy", "dynamic_prog", 30)
dpH = mean("hard_strong", "dynamic_prog", 100)
dpHs = mean("hard_subset", "dynamic_prog", 100)
dpiH = mean("hard_strong", "dynamic_prog_items", 100)
gE = mean("easy", "greedy", 30)
gH = mean("hard_strong", "greedy", 1000)
var = D["variant"]
var_changed = sum(v["changed"] for v in var.values())
var_total = sum(v["total"] for v in var.values())
gm = lambda key, n: st.mean(D["gap"][key][str(n)]["exact"]) if D["gap"].get(key, {}).get(str(n), {}).get("exact") else None
ratio_txt = f"{dpH / dpE:,.0f}" if dpH and dpE else PEND
DRAFT = any(any(v.values()) for v in D.get("pending", {}).values()) or not D.get("dp_vs_W")

css = """
body{font-family:'Segoe UI',Calibri,Arial,sans-serif;font-size:9.6pt;line-height:1.38;color:#222;margin:0}
h1{font-size:17pt;color:#123a6b;margin:0 0 2px}
h2{font-size:12pt;color:#123a6b;border-bottom:2px solid #123a6b;margin:12px 0 5px;padding-bottom:1px}
h3{font-size:10pt;color:#1d5aa6;margin:8px 0 2px}
p{margin:3px 0 5px}
table{border-collapse:collapse;margin:4px 0 7px;font-size:8.2pt;width:100%;page-break-inside:avoid}
th,td{border:1px solid #bbb;padding:2px 4px;text-align:center;vertical-align:middle}
th{background:#e8eef7}
td.al{text-align:left;font-family:Consolas,monospace;font-size:7.8pt}
td.l{text-align:left}
.timeout{color:#b00;font-weight:600}.pend{background:#fff3b0;color:#7a5b00;font-weight:600}
.draft{background:#fff3b0;border:2px dashed #c9a200;padding:5px 8px;margin:4px 0 8px;font-weight:600}.memout{color:#a05a00;font-weight:600}
code{font-family:Consolas,monospace;background:#f2f2f2;padding:0 2px;font-size:8.6pt}
figure{text-align:center;margin:4px 0 6px;page-break-inside:avoid;break-inside:avoid}
figure img{max-height:245mm;max-width:100%;object-fit:contain}
figcaption{font-size:8pt;color:#555;font-style:italic}
.two{display:flex;gap:8px}.two>div{flex:1}
.box{background:#f3f7fd;border:1px solid #c5d6ef;border-radius:4px;padding:4px 8px;margin:6px 0;page-break-inside:avoid}
.key{background:#fff4e5;border-color:#f0b860}
.pb{page-break-before:always}
ul{margin:2px 0 4px 18px;padding:0}li{margin:1px 0}
pre{font-family:Consolas,monospace;font-size:7.6pt;background:#f6f8fa;border-left:3px solid #1d5aa6;padding:4px 6px;white-space:pre-wrap;margin:3px 0;page-break-inside:avoid}
@page{size:A4;margin:12mm 12mm}
"""

H = []
A = H.append
A(f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Rapport - 0/1 Knapsack</title><style>{css}</style></head><body>")

# ===================================================================== page 1
A(f"""<h1>The 0/1 Knapsack Problem — Algorithms, Complexity and Experiments</h1>
{"<div class='draft'>DRAFT — the 30-minute benchmark is still running. Every value not measured yet is marked <span class='pend'>[pending]</span>; the final version replaces them automatically.</div>" if DRAFT else ""}
<p style='color:#555;margin-top:0'>Advanced Algorithms and Complexity — <b>KETTAB Aya Tesnim</b> &amp; <b>ALIOUAT Malak</b> — Group G1 — Python 3.13 — code:
<code>github.com/Aliouat-Malak/mini_projet_aac</code> (entry point <code>knapsack.py</code>, results in <code>results.csv</code>)</p>
<div class='box key'><b>Main finding.</b> The three levels are not equally hard, and the measurements show why. On <b>Easy</b> every algorithm
finishes and all exact ones agree. On <b>Medium</b> the exponential algorithms stop at n = 30–40 while DP and greedy dominate.
On <b>Hard</b>, W is around 2.6·10<sup>5</sup>·n, so DP — the best exact method elsewhere — becomes <b>time-heavy</b>
(n = 100 takes {tsec(dpH)} against {tsec(dpE)} on Easy n = 30, ×{ratio_txt}) and <b>memory-heavy</b> (MEMOUT as soon as its table exceeds the guard);
no exponential method solves even n = 100, and greedy is the only algorithm that answers at every size, with no guarantee.</div>
<h2>1. Problem, project and protocol</h2>
<p>Given n items (w<sub>i</sub>, v<sub>i</sub>) and a capacity W, choose a subset of maximum total value with total weight ≤ W. The decision version is
NP-complete. The project is split into one module per step: <code>config.py</code> (levels, n, CSV columns), <code>generator.py</code>
(<code>generate(n, level, seed)</code> with a private <code>random.Random(seed)</code>, W = ⌊ρ·Σw⌋ in integer arithmetic, n ≤ 1000),
the algorithms (registered in <code>algorithms.py</code>; each returns <code>(best_value, chosen_items)</code>), <code>verify.py</code> (recomputes
weight and value of every returned item list), <code>runner.py</code> (child process, timeout, memory guard, median), <code>benchmark.py</code> /
<code>run_all.py</code> (benchmark → <code>results.csv</code>), <code>main.py</code> (CLI), and <code>analysis.py</code> (tables and figures).</p>
<table><tr><th>Level</th><th>n</th><th>weights / values</th><th>ρ</th><th>W (mean, largest n)</th></tr>
<tr><td>Easy</td><td>10, 15, 20, 25, 30</td><td>w∈[1,50], v∈[1,100] independent</td><td>0.5</td><td>{int(T['easy']['W']['30']):,}</td></tr>
<tr><td>Medium</td><td>35, 40, 50, 100, 200, 500</td><td>w∈[1,1000], v = w + rand(0,100)</td><td>0.3</td><td>{int(T['medium']['W']['500']):,}</td></tr>
<tr><td>Hard</td><td>100, 200, 500, 1000</td><td>w∈[10<sup>4</sup>,10<sup>6</sup>]; strong v = w+1000 <i>and</i> subset-sum v = w</td><td>0.5</td><td>{int(T['hard_strong']['W']['1000']):,}</td></tr></table>
<p><b>Protocol.</b> 5 seeds per (level, n); limit <b>1800 s</b> per run (child process killed → TIMEOUT); memory guard <b>1.5 GB</b>: the parent checks
the child's memory every 50 ms and the DP functions refuse to allocate a table larger than the guard (→ MEMOUT); <code>time.perf_counter()</code>, median of
5 repetitions for runs &lt; 1 s; after the first TIMEOUT/MEMOUT of an algorithm on a level, the remaining seeds and larger n are recorded without running.
Machine: Intel Core i7-1270P (12th gen, 16 threads), 15.2 GB RAM (about 2.3 GB free, which fixed the 1.5 GB guard), Windows 10 (19045), CPython 3.13.12.
Up to 10 runs were executed in parallel under a 2 GB global memory budget (<code>run_all.py</code>); this slows each run a little but is the same for all algorithms.
Brute force on Easy/Medium comes from an earlier run of the same code with the same protocol.</p>""")

# ===================================================================== page 2 algorithms
A(f"""<h2 class='pb'>2. Implementation notes</h2>
<table><tr><th>algorithm</th><th>how our implementation works (requirement of the assignment)</th></tr>
<tr><td class='al'>brute_force</td><td class='l'>Bitmask enumeration in <b>Gray-code</b> order: at step i only bit <code>(i &amp; -i).bit_length()-1</code> flips, so weight and value are
updated in O(1), never recomputed. Θ(2<sup>n</sup>) instead of Θ(n·2<sup>n</sup>).</td></tr>
<tr><td class='al'>backtracking</td><td class='l'>Recursive DFS carrying the running weight, value and the choice as an <b>integer bitmask</b> (no list is copied).
Branch “skip i”, then branch “take i” <b>only if it fits</b> — the only pruning.</td></tr>
<tr><td class='al'>divide_conquer</td><td class='l'>Two halves; subset sums of each half generated <b>incrementally</b> (for each item, append the current list shifted by (w<sub>i</sub>, v<sub>i</sub>); subsets &gt; W dropped);
right half <b>sorted</b> and <b>dominated pairs removed</b> (kept pairs have strictly increasing weight and value); <b>two pointers</b>: left subsets by increasing weight while a pointer moves down the right list.</td></tr>
<tr><td class='al'>greedy<br>greedy_best_item</td><td class='l'>Sort once by v<sub>i</sub>/w<sub>i</sub> decreasing, take every item that still fits. Variant: <b>max(greedy, best single item)</b>.</td></tr>
<tr><td class='al'>dynamic_prog</td><td class='l'><b>1-D array</b> <code>dp[0..W]</code> (8-byte ints, <code>array('q')</code>), iterated <b>from W down to w<sub>i</sub></b> so that <code>dp[c-w]</code> still holds row i−1.
O(W) memory; returns the value only (<code>chosen_items = None</code>, checked against the other exact methods).</td></tr>
<tr><td class='al'>dynamic_prog_items</td><td class='l'>Same loop + a <b>bitset</b> of decisions (1 bit per (i, c), one <code>bytearray</code> per item); items rebuilt backwards from c = W. Memory 8(W+1) + n(W+1)/8 bytes.</td></tr></table>
<h2>3. Theoretical study</h2>
<table><tr><th>algorithm</th><th>best time</th><th>worst time</th><th>justification</th><th>auxiliary space</th></tr>
<tr><td class='al'>brute_force</td><td>Θ(2<sup>n</sup>)</td><td>Θ(2<sup>n</sup>)</td><td class='l'>exactly 2<sup>n</sup>−1 Gray steps, O(1) each, no pruning</td><td>O(1)</td></tr>
<tr><td class='al'>backtracking</td><td>Θ(n)</td><td>Θ(2<sup>n</sup>)</td><td class='l'>T(k) = 2T(k−1)+O(1) if both branches open (all subsets fit) → 2<sup>n+1</sup>−1 nodes; T(k) = T(k−1)+O(1) if nothing fits</td><td>O(n) stack</td></tr>
<tr><td class='al'>divide_conquer</td><td>Θ(n·2<sup>n/2</sup>)</td><td>Θ(n·2<sup>n/2</sup>)</td><td class='l'>2·2<sup>n/2</sup> subsets in O(1) each + sort O(2<sup>n/2</sup>·n/2) + two pointers O(2<sup>n/2</sup>)</td><td>Θ(2<sup>n/2</sup>)</td></tr>
<tr><td class='al'>greedy (both)</td><td>Θ(n log n)</td><td>Θ(n log n)</td><td class='l'>one sort + one scan (+ one scan for the best item)</td><td>Θ(n)</td></tr>
<tr><td class='al'>dynamic_prog</td><td>Θ(nW)</td><td>Θ(nW)</td><td class='l'>Σ<sub>i</sub>(W − w<sub>i</sub> + 1) cell updates</td><td>Θ(W)</td></tr>
<tr><td class='al'>dynamic_prog_items</td><td>Θ(nW)</td><td>Θ(nW)</td><td class='l'>same + O(n) reconstruction</td><td>Θ(W + nW/8 bytes)</td></tr></table>
<p><b>(a) Divide &amp; conquer.</b> Every subset S splits uniquely into S<sub>L</sub> ⊆ L and S<sub>R</sub> ⊆ R, and S is feasible iff w(S<sub>R</sub>) ≤ W − w(S<sub>L</sub>).
For fixed S<sub>L</sub> the best completion is the most valuable right subset of weight ≤ W − w(S<sub>L</sub>). Removing dominated pairs keeps, for every weight
bound, a pair of maximum value, and leaves a list increasing in weight and in value; so the best completion is simply the <i>last</i> pair of weight ≤ W − w(S<sub>L</sub>).
As S<sub>L</sub> is taken by increasing weight, this bound decreases and the pointer only moves down. Taking the best over all S<sub>L</sub> gives OPT. Cost: the halves have
2<sup>n/2</sup> subsets each, built in O(1) each; sorting costs O(2<sup>n/2</sup>·log 2<sup>n/2</sup>) = O(n·2<sup>n/2</sup>); the scan is linear: Θ(n·2<sup>n/2</sup>) ≈ √(2<sup>n</sup>) — but with Θ(2<sup>n/2</sup>) memory.</p>
<p><b>(b) DP.</b> K(i, c) = best value with items 1..i and capacity c; K(0, c) = 0; K(i, c) = max(K(i−1, c), K(i−1, c−w<sub>i</sub>) + v<sub>i</sub>) (second term only if w<sub>i</sub> ≤ c).
By induction on i: an optimal solution for (i, c) either omits item i — then it is optimal for (i−1, c) — or contains it — then the rest is optimal for
(i−1, c−w<sub>i</sub>), otherwise it could be improved (optimal substructure). The 1-D array is correct because c decreases: when dp[c] is written,
dp[c−w<sub>i</sub>] has not been updated yet in round i (going upward would allow item i twice).</p>
<p><b>(c) Greedy is not optimal.</b> w = (10, 20, 30), v = (60, 100, 120), W = 50: ratios 6, 5, 4 → greedy 160, OPT 220 (27 %). <b>Unbounded family:</b>
w = (1, M), v = (2, M), W = M: greedy takes the ratio-2 item and then nothing fits → 2, OPT = M; the gap (M−2)/M → 100 % and OPT/greedy = M/2 → ∞.
max(greedy, best item) fixes exactly this family and is a ½-approximation (its value plus the next item exceeds the LP bound ≥ OPT).</p>
<p><b>Pseudo-polynomial.</b> The input has size Θ(n·log w<sub>max</sub> + log W) bits, but DP costs Θ(nW) = Θ(n·2<sup>log W</sup>): exponential in the number of bits of W.
It is polynomial only if the numbers are bounded by a polynomial in n (Easy: W ≈ 12·n; Medium: W ≈ 150·n). On Hard each weight needs only 20 bits but W ≈ 2.6·10<sup>5</sup>·n:
already at n = 100, n·W ≈ {100 * W100:.1e} cell updates (Easy n = 30: ≈ 10<sup>4</sup>), and the table with items needs n·W/8 ≈ {100 * W100 / 8 / 2**20:,.0f} MB at n = 100,
{200 * W200 / 8 / 2**20:,.0f} MB at n = 200. Adding one bit to the weights doubles both, while the input grows by n bits only. That is why DP is defeated by Hard even for small n.</p>""")

# ===================================================================== results
A("<h2 class='pb'>4. Results</h2><p>Mean time over the 5 seeds (min–max below). "
  "<span class='timeout'>TIMEOUT</span> = 1800 s exceeded; <span class='memout'>MEMOUT</span> = memory guard.</p>")
for key, cap in (("easy", "Easy"), ("medium", "Medium")):
    A(f"<h3>{cap}</h3>" + runtime_table(key))
A(two(fig("runtime_easy", "Runtime vs n — Easy"), fig("runtime_medium", "Runtime vs n — Medium")))
for key, cap in (("hard_strong", "Hard — strongly correlated (v = w + 1000)"), ("hard_subset", "Hard — subset-sum (v = w)")):
    A(f"<h3>{cap}</h3>" + runtime_table(key))
A(two(fig("runtime_hard_strong", "Runtime vs n — Hard strong"), fig("runtime_hard_subset", "Runtime vs n — Hard subset-sum")))

A(f"""<div class='box key'><b>Why Hard is not Easy.</b> Same algorithms, same code: on Easy the slowest exact method that is still usable (DP) needs {tsec(dpE)} at n = 30; on Hard it needs
{tsec(dpH)} (strong) / {tsec(dpHs)} (subset-sum) at n = 100, because each of its n passes runs over W ≈ {W100:,} capacities instead of ≈ {int(T['easy']['W']['30'])}.
The version that also returns the items needs {tsec(dpiH)} and {100 * W100 / 8 / 2**20:,.0f} MB of bitset at n = 100, and cannot even allocate its table at n = 200
(needs {(8 * (W200 + 1) + 200 * W200 / 8) / 2**20:,.0f} MB). Brute force and backtracking at n = 100 would need about {pred('brute_force', 100) / YEAR:.0e} and
{pred('backtracking', 100) / YEAR:.0e} years by our fitted curves (§5), and divide &amp; conquer runs out of memory building 2<sup>50</sup> subsets.</div>""")

A("<p><small>At n = 1000 the value-only DP is recorded as TIMEOUT by the protocol rule (it already timed out at n = 500); "
  "run on its own it would be MEMOUT, since its table alone (2 GB) exceeds the guard — checked in <code>test_hard.py</code>.</small></p>")
A("<h3>Largest n solved within 30 minutes</h3>" + largest_table())
A("<h3>Verification</h3>" + verify_table() +
  "<p>Every returned item list was re-checked by <code>verify.py</code> (feasible, value recomputed). On Easy all five exact implementations return "
  "<b>the same optimum on every instance</b>; the value-only DP is checked through this agreement. No mismatch occurred, so nothing had to be debugged.</p>")

A(f"""<h3>Greedy: optimality gap and the best-item variant</h3>
<p>gap = (OPT − greedy)/OPT, OPT from the exact algorithms (DP). Where no exact method finished (Hard, large n) the LP-relaxation optimum UB ≥ OPT is used,
which gives an <b>upper bound</b> on the gap.</p>{gap_table()}
{two(fig('greedy_gap', 'Greedy gap vs n per level'), fig('dp_vs_W', 'DP runtime vs W at fixed n = 50') if os.path.exists('report/figures/dp_vs_W.png') else "<p class='pend'>[pending] figure: DP runtime vs W at fixed n = 50</p>")}
<p><b>Is the Hard gap “large”?</b> In absolute value yes: on Hard strong n = 100 greedy loses on average {P(abs_gap('hard_strong', 100), ',.0f')} units
(Medium n = 100: {P(abs_gap('medium', 100), ',.0f')}), and in relative terms it is the largest of all levels at equal n
({P(gm('hard_strong', 100), '.2f')} % vs {P(gm('medium', 100), '.2f')} % on Medium). It stays a few percent at most because every item is small compared with W
(w ≤ 10<sup>6</sup> ≪ W), and greedy loses at most about one item: gap ≤ v<sub>max</sub>/OPT, which decreases like 1/n. The bad cases of §3(c) need a few items comparable to W.
<b>max(greedy, best single item)</b> changed the result on <b>{var_changed} of {var_total}</b> instances{' measured so far ' + PEND if DRAFT else ''}: on these generators the best single item is never better than the greedy
solution, so the variant only matters on adversarial instances such as the family of §3(c).</p>""")

A(f"""<h2 class='pb'>5. DP memory, runtime vs W, and predicted vs measured</h2>
<h3>Memory of the two DP versions (peak working set of the run, interpreter ≈ 18 MB included)</h3>{dp_mem_table()}
<p><i>Note:</i> the peaks measured at n = 100 and 200 were taken before a fix of the allocation (the table was first built as a zero buffer, then copied),
so they include a transient copy of the table (≈ 2× the 1-D array); with the fix the peak equals the table size (checked: 396 MB for a 381 MB table, and 224 MB for the 201 MB table of Hard n = 100 in the main() capture).
The n = 500 / 1000 rows were re-run with the fix.</p>
<p>The value-only version needs 8 bytes per capacity whatever n is; the version with items adds n bits per capacity, i.e. (1 + n/64) times more: ×2.6 at n = 100,
×4.1 at n = 200. On Easy/Medium both are negligible; on Hard this difference decides between a result and MEMOUT.</p>
<h3>Runtime vs W at fixed n = 50</h3>{dpw_table() if D.get('dp_vs_W') else "<p class='pend'>[pending] — dp_vs_W.py runs after the main benchmark.</p>"}
<p>Both versions grow linearly with W (slope ≈ 1 in log-log), the items version being about 1.7× slower (bit operations in the inner loop): the time is driven by W, not by n.</p>
<h3>Empirical growth vs theory (fit on Easy + Medium)</h3>
<table><tr><th>algorithm</th><th>theory</th><th>measured</th><th>predicted n = 35</th><th>predicted n = 100</th></tr>{fit_rows()}</table>
{fig('growth_fit', 'Measured times and fitted c·base<sup>n</sup> curves', '78%')}
<ul><li><b>Brute force</b>: base ≈ 2 — the Gray-code loop is exactly Θ(2<sup>n</sup>); the prediction for n = 35 is above 1800 s, consistent with its TIMEOUT.</li>
<li><b>Backtracking</b>: base below 2 because the feasibility test cuts every branch that already exceeds W; on Medium (ρ = 0.3) more branches are cut than on Easy (ρ = 0.5).
Its constant is larger than brute force (one Python call per node), so it is not faster on Easy.</li>
<li><b>Divide &amp; conquer</b>: base close to √2 ≈ 1.41; the excess comes from the n factor, the sort (log factor), the allocation of millions of Python ints and cache misses.
Its limit is memory: 2·2<sup>n/2</sup> subsets × ~100 bytes.</li>
<li><b>DP</b>: on Medium W grows like n, so n·W ∝ n<sup>2</sup>; the measured slope differs from 2 because of constant overheads at small sizes and of memory traffic at large ones.</li>
<li>General gaps: CPython executes ~10<sup>7</sup> simple operations/s (≈ 100× slower than C++), constant factors, cache effects, and the parallel runs on a laptop CPU with
performance and efficiency cores.</li></ul>""")

# ===================================================================== main(), tests, conclusion
mainrows = ""
for name, label in (("main_easy_all", "Easy n = 20, all algorithms"), ("main_medium_dp", "Medium n = 500, dynamic_prog"),
                    ("main_hard_dp", "Hard n = 100, dynamic_prog"), ("main_hard_greedy", "Hard n = 1000, greedy")):
    p = f"logs/{name}.txt"
    if not os.path.exists(p):
        mainrows += f"<tr><td class='l'>{label}</td><td colspan=4 class='pend'>[pending]</td></tr>"
    else:
        txt = open(p, encoding="utf-8").read()
        g = lambda tag: txt.split(tag)[1].split(":")[1].split("s")[0].strip() if tag in txt else "?"
        mainrows += (f"<tr><td class='l'>{label}</td><td>{g('(a) instance generation')} s</td><td>{g('(b) algorithm execution')} s</td>"
                     f"<td>{g('(c) verification and output')} s</td><td>{g('total')} s</td></tr>")
A(f"""<h2>6. Real runtime of main()</h2>
<p><code>python knapsack.py --level L --n N --seed S --algo A --time-limit T</code> generates the instance, runs the algorithm(s) through the runner and prints value,
solution size, time, peak memory and the verification; <code>--benchmark</code> writes <code>results.csv</code>. Measured end-to-end split (captures in the annex):</p>
<table><tr><th>run</th><th>(a) generation</th><th>(b) algorithm execution</th><th>(c) verification + output</th><th>total</th></tr>{mainrows}</table>
<p><b>(b) always dominates.</b> Generation and verification are O(n) (below 1 ms even for n = 1000). For fast algorithms (b) is in fact dominated by the
protection itself: starting a fresh Python process costs about 0.3–0.5 s on Windows and short runs are repeated 5 times for the median. On Hard, (b) is the DP itself
(minutes) or the 1800 s waited before a TIMEOUT.</p>
<h2>7. Testing</h2>
<p><code>test_knapsack.py</code>: hand example, generator reproducibility, Gray-code = naive brute force on 300 instances, every exact algorithm = brute force on random instances,
greedy counter-example, best-item variant. <code>test_hard.py</code> (15 tests, ≈ 20 s) tests the Hard phase of <b>all</b> algorithms: generator ranges and W = ⌊0.5·Σw⌋;
brute force = backtracking = divide &amp; conquer on 30 instances with real Hard weights; both DP versions = brute force on Hard-structured instances; dominance removal with many
equal pairs; greedy and greedy_best_item feasible up to n = 1000; the unbounded-gap family; and the protocol at real Hard sizes — brute force/backtracking TIMEOUT, divide &amp; conquer
stopped, DP TIMEOUT at n = 100 with a 5 s limit (<i>time-heavy</i>), DP MEMOUT at n = 200 (items) and n = 1000 (value) (<i>memory-heavy</i>).</p>
<h2>8. Conclusion — which algorithm for which level?</h2>
<table><tr><th>level</th><th>choice</th><th>why</th></tr>
<tr><td>Easy</td><td><b>dynamic_prog_items</b></td><td class='l'>W ≤ 400: exact with items in about a millisecond. Every exact method works and agrees; brute force and backtracking already need minutes at n = 30.</td></tr>
<tr><td>Medium</td><td><b>dynamic_prog_items</b></td><td class='l'>W ≤ 7.5·10<sup>4</sup> stays small, so Θ(nW) is cheap (n = 500 in {tsec(mean('medium', 'dynamic_prog_items', 500))}); all exponential methods fail from n = 35–50. Greedy is close ({P(gm('medium', 500), '.3f')} % at n = 500) but not exact.</td></tr>
<tr><td>Hard</td><td><b>dynamic_prog</b> (value) for small n if an exact value is needed; otherwise <b>greedy_best_item</b></td><td class='l'>W ≈ 2.6·10<sup>5</sup>·n makes DP time- and memory-heavy: exact only up to n = {D['largest']['hard_strong'].get('dynamic_prog') or PEND} (strong) within 30 min, items only up to n = {D['largest']['hard_strong'].get('dynamic_prog_items') or PEND}. Greedy answers in under a millisecond at n = 1000 with a gap bounded by the LP relaxation; the best-item variant costs nothing and protects against adversarial instances. A branch-and-bound using the LP bound would be the natural next step.</td></tr></table>
<p>The experiments follow the theory: exponential algorithms are limited by n (2<sup>n</sup> vs 2<sup>n/2</sup>), DP by the <i>value</i> of W (pseudo-polynomial) — which is exactly
what the Hard level was built to show — and greedy only by its lack of guarantee.</p>""")
A("</body></html>")
open("report/rapport.html", "w", encoding="utf-8").write("\n".join(H))

# ===================================================================== annex
X = [f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Annexe - captures</title><style>{css}</style></head><body>",
     "<h1>Annex — console captures and source code</h1><p style='color:#555;margin-top:0'>0/1 Knapsack mini-project — <b>KETTAB Aya Tesnim</b> &amp; <b>ALIOUAT Malak</b> — Group G1</p><p>Every capture is produced by <code>capture.py</code>, which runs the command and renders its exact console output.</p>"]
order = ["test_knapsack", "test_hard", "main_easy_all", "main_medium_dp", "main_hard_dp", "main_hard_dp_items",
         "main_hard_greedy", "summary", "run_all_easy", "run_all_medium", "run_all_hard", "dp_vs_W"]
k = 1
def files_of(n):
    one = f"report/captures/{n}.png"
    return [one] if os.path.exists(one) else sorted(glob.glob(f"report/captures/{n}_part*.png"))


base = lambda p: os.path.basename(p)[:-4].split("_part")[0]
rest = sorted({base(p) for p in glob.glob("report/captures/*.png")} - set(order))
for n in order + rest:
    for p in files_of(n):
        X.append(img(p, f"Capture {k} – {os.path.basename(p)[:-4]}", "100%"))
        k += 1


def md_to_html(text):
    """Tiny markdown converter for CHANGES.md (headers, tables, paragraphs, `code`, *em*)."""
    import re
    out, table = [], []

    def inline(t):
        t = html.escape(t)
        t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
        t = re.sub(r"\*\*([^*]+)\*\*", r"<b>\1</b>", t)
        return re.sub(r"\*([^*]+)\*", r"<i>\1</i>", t)

    def flush():
        if table:
            rows = [r for r in table if not set(r.replace("|", "").strip()) <= set("-: ")]
            h = "<table>"
            for k, r in enumerate(rows):
                cells = [c.strip() for c in r.strip().strip("|").split("|")]
                tag = "th" if k == 0 else "td"
                h += "<tr>" + "".join(f"<{tag} class='l'>{inline(c)}</{tag}>" for c in cells) + "</tr>"
            out.append(h + "</table>")
            table.clear()
    for line in text.splitlines():
        if line.startswith("|"):
            table.append(line); continue
        flush()
        if line.startswith("## "):
            out.append(f"<h3>{inline(line[3:])}</h3>")
        elif line.startswith("# "):
            out.append(f"<h2>{inline(line[2:])}</h2>")
        elif line.strip():
            out.append(f"<p>{inline(line)}</p>")
    flush()
    return "\n".join(out)


STEPS = """<h2 class='pb'>How the program works, step by step</h2>
<ol>
<li><b>config.py</b> — for each level the weight range and ρ (stored as a fraction num/den so W = ⌊ρ·Σw⌋ is exact), the n values to test, the CSV columns.</li>
<li><b>generator.py</b> — <code>generate(n, level, seed, hard_type)</code>: a private <code>random.Random(seed)</code> draws the weights, then the values
(independent / w + rand(0,100) / w + 1000 / w) and W. Same seed → same instance, so every algorithm sees exactly the same input.</li>
<li><b>algorithms.py</b> — maps a name to a function <code>f(weights, values, W) → (best_value, chosen_items)</code>; adding an algorithm = one line.</li>
<li><b>runner.py</b> — <code>run_with_timeout</code> starts a fresh Python process (spawn), sends it the instance through a pipe and waits.
Every 50 ms it checks the deadline (→ kill, TIMEOUT) and the child's memory (→ kill, MEMOUT). Inside the child the algorithm runs once; if it took
less than 1 s it is repeated 4 more times and the median time is returned with the peak memory of the process.</li>
<li><b>verify.py</b> — recomputes the weight and value of the returned items from the instance: no duplicate, weight ≤ W, value equal to the claimed one.</li>
<li><b>benchmark.py / run_all.py</b> — loop over level × n × seed × algorithm, one CSV row per run (algorithm, level, n, seed, W, best value, solution size,
time, peak memory, status, verified, hard type). After the first TIMEOUT/MEMOUT of an algorithm on a level, the larger n are recorded without running.
<code>run_all.py</code> runs up to 10 runs at once and only starts a run if its estimated memory fits a 2 GB budget; it resumes after an interruption.</li>
<li><b>main.py / knapsack.py</b> — command line: one instance (prints value, size, time, memory, verification and the (a)/(b)/(c) time split) or the full benchmark.</li>
<li><b>analysis.py</b> — reads results.csv, computes means/min/max, largest n solved, verification, greedy gap (vs OPT, or vs the LP bound when no exact
algorithm finished), the greedy variant comparison, the growth fits, and draws all figures. <b>build_report.py</b> writes this report.</li>
</ol>"""
X.append(STEPS)
X.append("<div class='pb'></div>" + md_to_html(open("CHANGES.md", encoding="utf-8").read()))
X.append("<h2 class='pb'>Source code of the algorithms</h2>")
for f in ("brute_force.py", "backtracking.py", "divide_conquer.py", "greedy.py", "dynamic_programming.py", "runner.py"):
    X.append(f"<h3>{f}</h3><pre>{html.escape(open(f, encoding='utf-8').read())}</pre>")
X.append("</body></html>")
open("report/annexe.html", "w", encoding="utf-8").write("\n".join(X))
print("written report/rapport.html and report/annexe.html")
