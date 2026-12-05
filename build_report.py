"""Builds report/rapport.html from report/data.json, the figures and the captures.
Usage: python analysis.py && python build_report.py"""
import base64
import html
import json
import os
import statistics as st

D = json.load(open("report/data.json"))
T = D["tables"]


def img(path, cap, width="100%"):
    b = base64.b64encode(open(path, "rb").read()).decode()
    return (f'<figure><img src="data:image/png;base64,{b}" style="width:{width}">'
            f'<figcaption>{cap}</figcaption></figure>')


def FIG(n, c, w="88%"):
    return img(f"report/figures/{n}.png", c, w)


def CAPT(n, c, w="100%"):
    return img(f"report/captures/{n}.png", c, w)


def code(path, start=None, end=None):
    lines = open(path, encoding="utf-8").read().splitlines()[(start or 1) - 1:end]
    return "<pre class='code'>" + html.escape("\n".join(lines)) + "</pre>"


def tsec(t):
    if t is None:
        return "-"
    if t >= 100:
        return f"{t:.0f} s"
    if t >= 1:
        return f"{t:.2f} s"
    if t >= 1e-3:
        return f"{t * 1e3:.2f} ms"
    return f"{t * 1e6:.1f} µs"


def runtime_table(key):
    t = T[key]
    h = "<table><tr><th>algorithm</th>" + "".join(
        f"<th>n={n}<br><small>W≈{int(t['W'][str(n)]):,}</small></th>" for n in t["ns"]) + "</tr>"
    for a in t["algos"]:
        h += f"<tr><td class='al'>{a}</td>"
        for n in t["ns"]:
            c = t["cells"].get(f"{a}|{n}")
            if not c:
                h += "<td>-</td>"
            elif c["status"] != "OK":
                h += f"<td class='{c['status'].lower()}'>{c['status']}</td>"
            else:
                h += f"<td><b>{tsec(c['mean'])}</b><br><small>[{tsec(c['min'])} – {tsec(c['max'])}]</small></td>"
        h += "</tr>"
    return h + "</table>"


def gap_table():
    h = "<table><tr><th>level</th><th>n</th><th>reference</th><th>mean gap</th><th>min</th><th>max</th></tr>"
    for key in ("easy", "medium", "hard_strong", "hard_subset"):
        for n, g in D["gap"][key].items():
            v, ref = (g["exact"], "exact OPT") if g["exact"] else (g["bound"], "LP upper bound (gap ≤)")
            if not v:
                continue
            h += (f"<tr><td>{key.replace('_', ' ')}</td><td>{n}</td><td>{ref}</td><td><b>{st.mean(v):.4f} %</b></td>"
                  f"<td>{min(v):.4f} %</td><td>{max(v):.4f} %</td></tr>")
    return h + "</table>"


def largest_table():
    algos = ["brute_force", "backtracking", "divide_conquer", "dynamic_programming", "dp_numpy", "greedy"]
    h = "<table><tr><th>algorithm</th>" + "".join(f"<th>{k.replace('_', ' ')}</th>" for k in D["largest"]) + "</tr>"
    for a in algos:
        h += f"<tr><td class='al'>{a}{' (not exact)' if a == 'greedy' else ''}</td>"
        for k in D["largest"]:
            v = D["largest"][k].get(a)
            h += f"<td>{v if v else '<span class=timeout>none</span>'}</td>"
        h += "</tr>"
    return h + "</table>"


def verify_table():
    h = ("<table><tr><th>level</th><th>OK runs</th><th>OK runs whose solution re-check failed</th>"
         "<th>instances where ≥ 2 exact algorithms finished</th><th>agree</th><th>mismatch</th></tr>")
    for k, v in D["verify"].items():
        h += (f"<tr><td>{k.replace('_', ' ')}</td><td>{v['ok_runs']}</td><td>{v['unverified']}</td>"
              f"<td>{v['agree'] + v['mismatch']}</td><td>{v['agree']}</td><td>{v['mismatch']}</td></tr>")
    return h + "</table>"


def dpw_table():
    rows = D.get("dp_vs_W", {})
    Ks = sorted({int(k.split("|")[1]) for k in rows})
    h = "<table><tr><th>K (w ∈ [1,K])</th><th>mean W</th><th>dynamic_programming</th><th>dp_numpy</th><th>speed-up</th></tr>"
    for K in Ks:
        a, b = rows.get(f"dynamic_programming|{K}"), rows.get(f"dp_numpy|{K}")
        sa = tsec(a["mean"]) if a and a["mean"] else (a["status"] if a else "-")
        sb = tsec(b["mean"]) if b and b["mean"] else (b["status"] if b else "-")
        su = f"×{a['mean'] / b['mean']:.0f}" if a and b and a["mean"] and b["mean"] else "-"
        h += f"<tr><td>{K:,}</td><td>{int(b['W']):,}</td><td>{sa}</td><td>{sb}</td><td>{su}</td></tr>"
    return h + "</table>"


F = D["fits"]


def pred(a, n):
    return F[a]["c"] * F[a]["base"] ** n


YEAR = 3600 * 24 * 365
med = T["medium"]
Wm = med["W"]["500"]
tdp = med["cells"]["dynamic_programming|500"]["mean"]
tnp = med["cells"]["dp_numpy|500"]["mean"]
rate_py = 500 * Wm / tdp
rate_np = 500 * Wm / tnp
Wh = T["hard_strong"]["W"]


def dp_mem_gb(n):
    return 8 * n * (Wh[str(n)] + 1) / 2**30


def np_mem_gb(n):
    W = Wh[str(n)]
    return (9 * (W + 1) + n * (W + 8) / 8) / 2**30


def hard_np(key, field):
    c = T[key]["cells"]["dp_numpy|100"]
    return c[field]


hard_rows = "".join(
    f"<tr><td>{n}</td><td>{int(Wh[str(n)]):,}</td><td>{n * Wh[str(n)]:.2e}</td>"
    f"<td>{dp_mem_gb(n):,.1f} GB</td><td>{n * Wh[str(n)] / rate_py / 3600:,.1f} h</td>"
    f"<td>{np_mem_gb(n):,.2f} GB</td><td>{n * Wh[str(n)] / rate_np:,.0f} s</td></tr>" for n in (100, 200, 500, 1000))
expo_rows = ""
for a, label in (("brute_force", "2<sup>n</sup>"), ("backtracking", "≤ 2<sup>n</sup> (feasibility pruning)"),
                 ("divide_conquer", "n·2<sup>n/2</sup>")):
    f = F[a]
    expo_rows += (f"<tr><td class='al'>{a}</td><td>{label}</td><td>{f['base']:.3f}</td><td>{f['c']:.2e}</td>"
                  f"<td>{pred(a, 35):,.0f} s</td><td>{pred(a, 100) / YEAR:.1e} years</td></tr>")

gap_hard_strong_ub = max(max(g["bound"]) for g in D["gap"]["hard_strong"].values() if g["bound"])
gap_hard_subset_ub = max(max(g["bound"]) for g in D["gap"]["hard_subset"].values() if g["bound"])
gap_strong_100 = st.mean(D["gap"]["hard_strong"]["100"]["exact"])
gap_subset_100 = st.mean(D["gap"]["hard_subset"]["100"]["exact"])
np100 = hard_np("hard_strong", "mean")
np100_mem = D["mem"]["hard_strong"].get("dp_numpy|100")

cpu = "12th Gen Intel® Core™ i7-1270P (16 logical cores)"
css = """
body{font-family:'Segoe UI',Calibri,Arial,sans-serif;font-size:10.5pt;line-height:1.45;color:#222;max-width:900px;margin:auto;padding:0 18px}
h1{font-size:19pt;color:#123a6b;border-bottom:3px solid #123a6b;padding-bottom:4px;margin-top:28px;page-break-before:always}
h1.first{page-break-before:avoid}
h2{font-size:13.5pt;color:#1d5aa6;margin-top:20px;border-bottom:1px solid #ccd}
table{border-collapse:collapse;margin:8px 0 12px;font-size:9pt;width:100%;page-break-inside:avoid}
th,td{border:1px solid #bbb;padding:3px 5px;text-align:center;vertical-align:middle}
th{background:#e8eef7}
td.al{text-align:left;font-family:Consolas,monospace;font-size:8.6pt}
td.l{text-align:left}
.timeout{color:#b00;font-weight:600}.memout{color:#a05a00;font-weight:600}
pre.code{background:#f6f8fa;border:1px solid #dde;border-left:4px solid #1d5aa6;padding:6px 8px;font-size:8.2pt;line-height:1.3;white-space:pre-wrap;page-break-inside:avoid}
code{font-family:Consolas,monospace;background:#f2f2f2;padding:0 3px;font-size:9pt}
figure{text-align:center;margin:10px 0 14px;page-break-inside:avoid}figure img{border:1px solid #ddd}
figcaption{font-size:8.8pt;color:#555;font-style:italic;margin-top:3px}
.box{background:#f3f7fd;border:1px solid #c5d6ef;border-radius:5px;padding:8px 12px;margin:10px 0;page-break-inside:avoid}
.warn{background:#fff7e6;border-color:#f0c36d}
.cover{text-align:center;padding-top:120px;min-height:880px}
.cover h1{border:none;font-size:28pt;page-break-before:avoid}
.pipe{display:flex;flex-wrap:wrap;gap:6px;justify-content:center;margin:10px 0}
.pipe div{border:1px solid #1d5aa6;border-radius:5px;padding:5px 8px;font-size:8.8pt;background:#f3f7fd}
.pipe span{align-self:center;color:#1d5aa6;font-weight:bold}
@page{size:A4;margin:15mm 13mm}
"""


def card(best, worst, space, exact):
    return (f"<table><tr><th>exact?</th><th>best-case time</th><th>worst-case time</th><th>auxiliary space</th></tr>"
            f"<tr><td>{exact}</td><td>{best}</td><td>{worst}</td><td>{space}</td></tr></table>")


H = []
A = H.append
A(f"<!DOCTYPE html><html><head><meta charset='utf-8'><title>Rapport - 0/1 Knapsack</title><style>{css}</style></head><body>")
A("""<div class='cover'><p style='color:#666'>Advanced Algorithms and Complexity (AAC) — Mini-project</p>
<h1>The 0/1 Knapsack Problem<br><span style='font-size:16pt;color:#1d5aa6'>Algorithms, Complexity and Experiments</span></h1>
<p style='margin-top:60px;font-size:13pt'><b>Malak Aliouat</b></p>
<p>Repository: <code>github.com/Aliouat-Malak/mini_projet_aac</code></p>
<p>Language: Python 3.13 — December 2026</p>
<div class='box' style='text-align:left;margin-top:70px'><b>Contents</b><ol>
<li>Introduction</li><li>How the project is built — every step</li><li>Experimental setup</li>
<li>The algorithms: how they work, complexity, proofs</li><li>Testing (session tests and the Hard phase)</li>
<li>Results: tables, figures, verification</li><li>Theoretical study vs measurements</li>
<li>Real runtime of main()</li><li>Conclusion</li><li>Appendix — console captures</li></ol></div></div>""")

# 1 ---------------------------------------------------------------------------
A("""<h1 class='first' style='page-break-before:always'>1. Introduction</h1>
<p>Given <i>n</i> items with weights <i>w<sub>i</sub></i> and values <i>v<sub>i</sub></i> and a capacity <i>W</i>, the 0/1 Knapsack
problem asks for a subset <i>S</i> that maximises Σ<sub>i∈S</sub> v<sub>i</sub> subject to Σ<sub>i∈S</sub> w<sub>i</sub> ≤ W.
The decision version is NP-complete, so no polynomial algorithm is known; the interesting question is <i>how far</i> each
algorithmic paradigm can go, and <i>why</i>.</p>
<p>In this project we implemented five algorithms (brute force, backtracking, divide &amp; conquer / meet-in-the-middle,
greedy, dynamic programming), a reproducible instance generator for three difficulty levels, a protected runner (timeout and
memory guard), a benchmark that writes <code>results*.csv</code>, and a <code>main()</code> entry point. For the <b>Hard</b>
level we added a vectorised dynamic-programming variant (<code>dp_numpy</code>), a memory guard that also works on Windows, a
dedicated test-suite (<code>test_hard.py</code>) and a fast parallel driver (<code>run_hard.py</code>). Every number, table and figure in
this report is produced by the scripts of the repository, and every console output is captured as an image.</p>""")

# 2 ---------------------------------------------------------------------------
A("""<h1>2. How the project is built — every step</h1>
<p>The project follows the steps of the assignment. Each step is one small module, so each part can be tested on its own.</p>
<div class='pipe'><div>config.py<br><small>levels, n, CSV columns</small></div><span>→</span><div>generator.py<br><small>generate(n, level, seed)</small></div><span>→</span>
<div>algorithms.py<br><small>registry name → f(w,v,W)</small></div><span>→</span><div>runner.py<br><small>child process, timeout,<br>memory guard, median</small></div><span>→</span>
<div>verify.py<br><small>independent check</small></div><span>→</span><div>benchmark.py<br><small>results.csv</small></div><span>→</span><div>report.py / analysis.py<br><small>tables + plots</small></div></div>
<table><tr><th>Step</th><th>File</th><th>What it does and how it works</th></tr>
<tr><td>1</td><td class='al'>config.py</td><td class='l'>Constants: weight range and ρ for each level (ρ stored as a fraction <code>num/den</code>, so W = ⌊ρ·Σw⌋ is computed with integers only and has no floating-point error), the values of n per level, and the CSV column list.</td></tr>
<tr><td>2</td><td class='al'>generator.py</td><td class='l'><code>generate(n, level, seed, hard_type)</code> uses a <i>private</i> <code>random.Random(seed)</code>, so the same seed always gives the same instance and nothing else in the program can change it. Easy: independent values; Medium: v = w + rand(0,100); Hard: v = w + 1000 (<i>strong</i>) or v = w (<i>subset-sum</i>). It rejects n &gt; 1000.</td></tr>
<tr><td>3</td><td class='al'>brute_force.py</td><td class='l'>Exhaustive search in Gray-code order (incremental update, Θ(2<sup>n</sup>)), plus a naive Θ(n·2<sup>n</sup>) baseline used only for cross-checking.</td></tr>
<tr><td>4</td><td class='al'>verify.py</td><td class='l'>Recomputes the weight and value of the returned item list from scratch: no duplicates, weight ≤ W, value equal to the claimed value. Every OK run of the benchmark is verified.</td></tr>
<tr><td>5</td><td class='al'>runner.py</td><td class='l'>Runs one algorithm in a <i>spawned child process</i>. The parent waits at most <code>time_limit</code> seconds and then kills the child → <b>TIMEOUT</b>. Runs shorter than 1 s are repeated 5 times and the <b>median</b> is kept. The memory guard gives <b>MEMOUT</b> (see §2.1).</td></tr>
<tr><td>6</td><td class='al'>benchmark.py</td><td class='l'>Loops over level × n × seed × algorithm, writes one CSV row per run, flushes after each row and <b>resumes</b> (rows already in the CSV are skipped). After the first TIMEOUT/MEMOUT of an algorithm on a level, larger n are recorded with the same status without running, as the protocol allows.</td></tr>
<tr><td>7</td><td class='al'>report.py</td><td class='l'>Summary tables (mean/min/max) and the log-scale runtime plot.</td></tr>
<tr><td>8</td><td class='al'>main.py</td><td class='l'>Command-line interface: a single run (prints value, solution size, time, peak memory and whether it was verified) or the full benchmark; prints the machine description and the end-to-end time split (a) generation, (b) algorithms, (c) verification and output.</td></tr>
<tr><td>9–12</td><td class='al'>backtracking.py<br>divide_conquer.py<br>greedy.py<br>dynamic_programming.py</td><td class='l'>The four other algorithms, added one per session and registered in <code>algorithms.py</code>; each came with its tests in <code>test_knapsack.py</code>.</td></tr>
<tr><td>13 (Hard)</td><td class='al'>dp_numpy.py<br>test_hard.py<br>run_hard.py<br>dp_vs_W.py<br>analysis.py<br>capture.py<br>build_report.py</td><td class='l'>Hard phase: vectorised DP with a bit-packed decision table, Hard-level test-suite, fast parallel driver for the Hard benchmark, the DP-vs-W experiment, every table and figure of this report, console capture to PNG, and this report.</td></tr></table>
<h2>2.1 A memory guard that works on Windows</h2>
<p>The original runner used <code>resource.setrlimit</code>, which does not exist on Windows (our machine), so the memory guard was
silently disabled: on the Hard level the list-based DP would try to allocate tens of GB and freeze the PC. We replaced the single
<code>poll(time_limit)</code> with a loop that checks both the deadline and the resident memory of the child every 50 ms
(<code>psutil</code>). Above the limit the child is killed and the run is recorded as MEMOUT. <code>dp_numpy</code> also checks its own
memory estimate before allocating, so it fails at once (MEMOUT) instead of after a long allocation.</p>""" + code("runner.py", 71, 102))

# 3 ---------------------------------------------------------------------------
A(f"""<h1>3. Experimental setup</h1>
<table><tr><th>CPU</th><td class='l'>{cpu}</td></tr><tr><th>RAM</th><td class='l'>15.2 GB total (about 2 GB free during the Hard runs)</td></tr>
<tr><th>OS</th><td class='l'>Windows 10 Enterprise 10.0.19045</td></tr><tr><th>Language</th><td class='l'>CPython 3.13.12; NumPy 2.4.2 (only for <code>dp_numpy</code>)</td></tr>
<tr><th>Timer</th><td class='l'><code>time.perf_counter()</code>, median of 5 runs when a run is shorter than 1 s</td></tr>
<tr><th>Seeds</th><td class='l'>5 instances (seeds 1–5) per (level, n); mean, min and max are reported</td></tr></table>
<table><tr><th>Level</th><th>n</th><th>weights / values</th><th>ρ</th><th>time limit</th><th>memory limit</th></tr>
<tr><td>Easy</td><td>10, 15, 20, 25, 30</td><td>w∈[1,50], v∈[1,100] independent</td><td>0.5</td><td>1800 s</td><td>2048 MB</td></tr>
<tr><td>Medium</td><td>35, 40, 50, 100, 200, 500</td><td>w∈[1,1000], v = w + rand(0,100)</td><td>0.3</td><td>1800 s</td><td>2048 MB</td></tr>
<tr><td>Hard</td><td>100, 200, 500, 1000</td><td>w∈[10<sup>4</sup>,10<sup>6</sup>], v = w+1000 (strong) <i>and</i> v = w (subset-sum)</td><td>0.5</td><td><b>120 s</b></td><td><b>1024 MB</b></td></tr></table>
<div class='box warn'><b>Why the Hard level uses 120 s / 1 GB instead of 1800 s / 2 GB.</b> The goal was to run the Hard phase as fast
as possible. This does <i>not</i> change any status: (i) our own fitted growth curves (§7) give about {pred('divide_conquer', 100) / YEAR:.0e} years for
divide &amp; conquer and {pred('brute_force', 100) / YEAR:.0e} years for brute force at n = 100, so they time out under any limit; (ii) the list-based DP needs
about {dp_mem_gb(100):.0f} GB at n = 100, far above 2 GB and above the machine's RAM; (iii) <code>dp_numpy</code> needs about {np_mem_gb(200):.2f} GB at n = 200,
so with only about 2 GB free it would also be MEMOUT on this PC. The 1 GB limit was set by the free RAM of the machine.
With these settings the <b>whole Hard benchmark (2 hard types × 4 values of n × 5 seeds × 6 algorithms = 240 rows) ran in 125 s</b>
thanks to <code>run_hard.py</code>, which runs the CPU-only algorithms in parallel and the memory-heavy ones one after the other.</div>
<p><b>Note on the Easy and Medium data.</b> The Easy and Medium results come from the full protocol (1800 s, 2 GB) run before the Hard phase;
for this report only the <code>dp_numpy</code> rows were added to them (same seeds, same machine).</p>""")

# 4 ---------------------------------------------------------------------------
A("<h1>4. The algorithms — how they work, complexity and proofs</h1>")
A("<h2>4.1 Brute force (Gray code)</h2>" + card("Θ(2<sup>n</sup>)", "Θ(2<sup>n</sup>)", "O(1) (+ O(n) for the output)", "yes") + """
<p><b>How our code works.</b> A subset is a bitmask. Instead of counting 0, 1, 2, … (where many bits can change at once), we visit masks in
<b>Gray-code order</b>: at step <i>i</i> exactly one bit flips, the bit <code>b = (i &amp; -i).bit_length() - 1</code> (the index of the lowest set
bit of <i>i</i>). If that item enters we add its weight and value; if it leaves we subtract them. This O(1) update makes the whole search
Θ(2<sup>n</sup>) instead of Θ(n·2<sup>n</sup>) for the naive version, which recomputes every subset.</p>""" + code("brute_force.py", 13, 31) + """
<p><b>Complexity.</b> The loop runs exactly 2<sup>n</sup>−1 times whatever the instance (there is no pruning), so best = worst = Θ(2<sup>n</sup>).
Only a few integers are stored, so the auxiliary space is O(1). <b>Correctness:</b> the Gray code is a bijection on {0, …, 2<sup>n</sup>−1}, so every
subset is examined exactly once and the best feasible one is kept.</p>""")
A("<h2>4.2 Backtracking</h2>" + card("Θ(n) (no item fits)", "Θ(2<sup>n</sup>) nodes, O(n·2<sup>n</sup>) with list copies",
                                     "O(n) (recursion depth n + current list)", "yes") + """
<p><b>How our code works.</b> <code>search(i, cur_weight, cur_value)</code> decides item <i>i</i>: first the branch “skip item i”, then the
branch “take item i” <b>only if it still fits</b> (<code>cur_weight + w[i] ≤ W</code>). At depth n the current value is compared with the best one,
and the item list is copied only when a better solution is found.</p>""" + code("backtracking.py", 1, 36) + """
<p><b>Complexity.</b> Recurrence on the number k of remaining items: T(k) = 2·T(k−1) + O(1) when both branches are open, T(k) = T(k−1) + O(1)
when the take-branch is cut. Worst case (every subset feasible, e.g. W ≥ Σw): 2<sup>n+1</sup>−1 nodes = Θ(2<sup>n</sup>); each improvement copies
up to n indices, hence O(n·2<sup>n</sup>) as an upper bound. Best case (no item fits): a single chain of n nodes = Θ(n). Space: recursion depth n+1
plus the current list = O(n). Python's default recursion limit (1000) means the code could not even run at n = 1000, another reason the
Hard level is out of reach. Because branches heavier than W are cut, the measured growth base is 1.83 instead of 2 (§7). The code has no
<i>bound</i> pruning (for example the fractional upper bound); adding it would be the next improvement (branch and bound).</p>""")
A("<h2>4.3 Divide &amp; conquer — meet in the middle</h2>" + card("Θ(n·2<sup>n/2</sup>)", "Θ(n·2<sup>n/2</sup>)",
                                                               "Θ(2<sup>n/2</sup>) (right-half subsets)", "yes") + """
<p><b>How our code works.</b> Split the items into L = the first ⌊n/2⌋ items and R = the rest. (1) Enumerate the 2<sup>|R|</sup> subsets of R and keep the
feasible ones as (weight, value, mask). (2) Sort them by weight and build a <b>prefix maximum</b>: <code>prefix_values[k]</code> is the best value among the
k+1 lightest subsets (with its mask). (3) For every subset of L with weight w<sub>L</sub> ≤ W, <code>bisect_right</code> finds the last right
subset of weight ≤ W − w<sub>L</sub>; the best completion is <code>prefix_values[pos]</code>. (4) Keep the best total and rebuild the indices from the two masks.</p>"""
  + code("divide_conquer.py", 58, 82) + """
<p><b>Proof sketch (correctness).</b> Any subset S splits uniquely into S<sub>L</sub> = S∩L and S<sub>R</sub> = S∩R, and S is feasible iff
w(S<sub>R</sub>) ≤ W − w(S<sub>L</sub>). For a fixed S<sub>L</sub>, the best S<sub>R</sub> is the maximum value among right subsets of weight ≤ W − w(S<sub>L</sub>).
After sorting by weight these subsets form a prefix of the list, and the prefix maximum gives exactly this maximum. Taking the maximum
over all 2<sup>|L|</sup> choices of S<sub>L</sub> therefore gives the maximum over all feasible S, which is OPT.</p>
<p><b>Why O(n·2<sup>n/2</sup>).</b> Step 1: 2<sup>n/2</sup> masks × n/2 bits = O(n·2<sup>n/2</sup>). Step 2: sorting m ≤ 2<sup>n/2</sup> entries costs
O(m log m) = O(2<sup>n/2</sup>·n/2). Step 3: 2<sup>n/2</sup> masks × (n/2 to sum the weights + log 2<sup>n/2</sup> = n/2 for the binary search) = O(n·2<sup>n/2</sup>).
The total is Θ(n·2<sup>n/2</sup>) in every case (all masks are always enumerated), roughly the <i>square root</i> of brute force. The price is memory:
Θ(2<sup>n/2</sup>) tuples, each costing about 100 bytes in Python. At n = 100 (2<sup>50</sup> subsets) the list exceeds any RAM, which is exactly
the <b>MEMOUT</b> we observe on the Hard level after about 25 s.</p>""")
A("<h2>4.4 Greedy (value/weight ratio)</h2>" + card("Θ(n log n)", "Θ(n log n)", "Θ(n)", "<b>no</b> (heuristic)") + """
<p><b>How our code works.</b> Compute r<sub>i</sub> = v<sub>i</sub>/w<sub>i</sub>, sort the pairs (r<sub>i</sub>, i) in decreasing order, then scan once and take every
item that still fits (it does not stop at the first item that does not fit).</p>""" + code("greedy.py", 1, 29) + """
<p><b>Complexity.</b> n divisions + one sort Θ(n log n) + one Θ(n) scan. It does not depend on W, so it is the only algorithm unaffected by the Hard
level (n = 1000 in under 1 ms). <b>Why it is not optimal.</b> Counter-example (used in our tests): w = (10, 20, 30), v = (60, 100, 120), W = 50.
The ratios are 6, 5, 4, so greedy takes items 0 and 1 (value 160) and item 2 no longer fits; the optimum takes items 1 and 2 (value 220), a gap of 27 %.
<b>A family with an arbitrarily large gap:</b> two items a = (w=1, v=2) and b = (w=M, v=M), W = M. Ratio(a) = 2 &gt; ratio(b) = 1, so greedy takes a,
then b does not fit: value 2, while OPT = M. The gap (M−2)/M tends to 100 % and the ratio OPT/greedy = M/2 tends to ∞ as M grows. (Returning
max(greedy, best single item) would make it a 2-approximation.) On our generated instances the gap is small (§6.7) because values are
correlated with weights and each item is small compared with W: greedy loses at most about the value of one item, i.e. about v<sub>max</sub>/OPT.</p>""")
A("<h2>4.5 Dynamic programming</h2>" + card("Θ(nW)", "Θ(nW)", "Θ(nW) (decision table) + Θ(W)", "yes") + """
<p><b>Recurrence.</b> K(i, c) = the best value using items 1..i with capacity c: K(0, c) = 0, and
K(i, c) = max( K(i−1, c), K(i−1, c−w<sub>i</sub>) + v<sub>i</sub> ) if w<sub>i</sub> ≤ c, else K(i−1, c). OPT = K(n, W).</p>
<p><b>Proof sketch.</b> By induction on i. An optimal solution for (i, c) either does not contain item i — then it is an optimal solution for
(i−1, c) — or contains it — then the rest must be an optimal solution for (i−1, c−w<sub>i</sub>), otherwise replacing it by a better one would improve
(i, c) (optimal substructure). The maximum of the two cases is therefore K(i, c).</p>
<p><b>How our code works.</b> One 1-D array <code>dp[c]</code> holds row i−1. For item i the capacities are scanned <b>from W down to w<sub>i</sub></b>, so that
<code>dp[c − w]</code> still contains row i−1 (scanning upwards would allow the same item to be taken twice — the unbounded knapsack). A table
<code>take[i][c]</code> records each decision, and the item set is rebuilt backwards from c = W in O(n).</p>""" + code("dynamic_programming.py", 1, 38) + f"""
<p><b>Complexity.</b> Σ<sub>i</sub>(W − w<sub>i</sub> + 1) = Θ(nW) cell updates in every case. Memory: the <code>take</code> table is n lists of W+1 Python
references (8 bytes each), i.e. 8·n·W bytes. At n = 100 on the Hard level (W ≈ {Wh['100']:,.0f}) that is about {dp_mem_gb(100):.0f} GB.</p>""")
A("<h2>4.6 Hard phase: <code>dp_numpy</code> — vectorised DP</h2>" + card("Θ(nW)", "Θ(nW)", "≈ 9·W + n·W/8 bytes", "yes") + f"""
<p>Same recurrence, but each row is updated with whole-array NumPy operations (loops in C instead of Python) and each decision row is stored
as <b>bits</b> (<code>np.packbits</code>), 64 times less memory than a list of Python booleans. Values are stored as int32 when Σv &lt; 2<sup>31</sup>.
The overlap problem of the 1-D array is solved by first copying K(i−1, c−w)+v into a buffer, then taking the element-wise maximum.
It is still pseudo-polynomial (Θ(nW) operations); only the constant changes. Measured throughput: about {rate_np:.1e} cell updates/s against
about {rate_py:.1e} for the list version (×{rate_np / rate_py:.0f}).</p>""" + code("dp_numpy.py", 22, 57))

# 5 ---------------------------------------------------------------------------
A(f"""<h1>5. Testing</h1>
<h2>5.1 Correctness tests from each session (<code>test_knapsack.py</code>)</h2>
<p>Hand example (w = 2,3,4; v = 3,4,5; W = 5 → 7); reproducibility of the generator; Gray-code brute force = naive brute force on 300 random
instances of all levels; divide &amp; conquer = brute force on 100 random instances; greedy validity and the 160 vs 220 counter-example;
DP = brute force on 100 Easy instances.</p>{CAPT('test_knapsack', 'Capture 1 – python test_knapsack.py', '75%')}
<h2>5.2 Hard-phase test-suite (<code>test_hard.py</code>): 13 tests in about 20 s</h2>
<p>The exponential exact algorithms cannot run at n = 100, so the suite checks <b>correctness on small instances with the Hard structure</b>
(same weight range 10<sup>4</sup>–10<sup>6</sup>, same correlations) and the <b>protocol behaviour at the real Hard sizes</b> with very short limits, so
the whole file stays fast.</p>
<table><tr><th>group</th><th>test</th><th>what is checked</th></tr>
<tr><td rowspan=4>generator</td><td class='al'>test_ranges_and_capacity</td><td class='l'>n = 100…1000, both types: w ∈ [10<sup>4</sup>,10<sup>6</sup>], W = ⌊0.5·Σw⌋, v = w+1000 or v = w</td></tr>
<tr><td class='al'>test_reproducible</td><td class='l'>same seed → same instance, another seed → another instance</td></tr>
<tr><td class='al'>test_n_limit</td><td class='l'>n = 1001 is rejected</td></tr>
<tr><td class='al'>test_W_is_huge</td><td class='l'>W &gt; 10<sup>7</sup> already at n = 100 (the cause of the DP difficulty)</td></tr>
<tr><td rowspan=3>exact agreement</td><td class='al'>test_exponential_vs_dp_numpy</td><td class='l'>brute force, backtracking, D&amp;C and dp_numpy give the same optimum on 30 Hard-structured instances (n = 8, 12, 16 × 5 seeds × 2 types), each solution verified</td></tr>
<tr><td class='al'>test_python_dp_vs_dp_numpy</td><td class='l'>list DP = dp_numpy = brute force (weights divided by 1000 so that the list DP fits)</td></tr>
<tr><td class='al'>test_dp_numpy_real_hard_n100</td><td class='l'>dp_numpy solves a <i>real</i> Hard instance (n = 100, W ≈ 2.7·10<sup>7</sup>) in under 60 s, verified, value ≥ greedy</td></tr>
<tr><td rowspan=2>greedy</td><td class='al'>test_valid_on_all_hard_sizes</td><td class='l'>40 Hard instances up to n = 1000: the solution is always feasible and consistent</td></tr>
<tr><td class='al'>test_greedy_not_optimal_on_hard</td><td class='l'>on subset-sum instances greedy is strictly worse than OPT at least once</td></tr>
<tr><td rowspan=4>limits (protocol)</td><td class='al'>test_exponential_timeout</td><td class='l'>brute force and backtracking at n = 100 → TIMEOUT (2 s limit)</td></tr>
<tr><td class='al'>test_divide_conquer_stops</td><td class='l'>D&amp;C at n = 100 is stopped (TIMEOUT or MEMOUT)</td></tr>
<tr><td class='al'>test_python_dp_memout</td><td class='l'>list DP at n = 100 → MEMOUT (the new Windows memory guard works)</td></tr>
<tr><td class='al'>test_dp_numpy_memout_n1000</td><td class='l'>dp_numpy at n = 1000 → MEMOUT immediately (estimate above the limit)</td></tr></table>
{CAPT('test_hard', 'Capture 2 – python test_hard.py -v : 13 tests OK')}""")

# 6 ---------------------------------------------------------------------------
A("<h1>6. Results</h1><p>Each cell gives the <b>mean</b> time over the 5 seeds, with [min – max] below. "
  "<span class='timeout'>TIMEOUT</span> / <span class='memout'>MEMOUT</span> are recorded by the runner; larger n after the first failure "
  "are recorded without running.</p>")
for i, (key, cap) in enumerate((("easy", "Easy"), ("medium", "Medium"), ("hard_strong", "Hard – strongly correlated (v = w + 1000)"),
                                ("hard_subset", "Hard – subset-sum (v = w)")), 1):
    A(f"<h2>6.{i} {cap}</h2>" + runtime_table(key) + FIG(f"runtime_{key}", f"Runtime vs n, {cap} (log-scale y, bars = min/max)"))
A(f"<h2>6.5 Largest n solved (within the limits)</h2>" + largest_table() +
  f"<p>On the Hard level the only exact algorithm that solves anything is <code>dp_numpy</code> (n = 100, about {np100:.1f} s and "
  f"{np100_mem:.0f} MB). Greedy always answers (n = 1000 in under 1 ms) but without any guarantee.</p>")
A("<h2>6.6 Verification table</h2>" + verify_table() +
  "<p>Every OK run's solution was re-checked by <code>verify.py</code> (0 failures). On Easy all five exact implementations "
  "(the four exact algorithms plus dp_numpy) return the <b>same optimal value on all 25 instances</b>. On Medium all exact algorithms that "
  "finished agree as well, so no mismatch had to be debugged. On the Hard level only one exact method finishes, so agreement is checked "
  "in <code>test_hard.py</code> on smaller Hard-structured instances instead.</p>")
A("<h2>6.7 Greedy optimality gap</h2><p>gap = (OPT − greedy)/OPT × 100 %, with OPT from the best exact algorithm. When no exact algorithm finished "
  "(Hard, n ≥ 200) we use the <b>LP-relaxation bound</b> UB ≥ OPT, so (UB − greedy)/UB is an <b>upper bound</b> on the real gap.</p>"
  + gap_table() + FIG("greedy_gap", "Greedy gap vs n (UB = upper bound from the LP relaxation)"))
A("<h2>6.8 DP runtime vs W at fixed n = 50</h2>" + dpw_table() +
  FIG("dp_vs_W", "DP time vs W (log-log): both lines have slope ≈ 1, i.e. time ∝ W") +
  "<p>With a 1 GB guard the list DP is already MEMOUT at W ≈ 6·10<sup>6</sup> (n = 50); dp_numpy keeps growing linearly up to W ≈ 1.4·10<sup>7</sup>.</p>")

# 7 ---------------------------------------------------------------------------
A(f"""<h1>7. Theoretical study vs measurements</h1>
<h2>7.1 Summary of complexities</h2>
<table><tr><th>algorithm</th><th>best time</th><th>worst time</th><th>auxiliary space</th><th>exact</th></tr>
<tr><td class='al'>brute_force (Gray)</td><td>Θ(2<sup>n</sup>)</td><td>Θ(2<sup>n</sup>)</td><td>O(1)</td><td>yes</td></tr>
<tr><td class='al'>brute_force_naive</td><td>Θ(n·2<sup>n</sup>)</td><td>Θ(n·2<sup>n</sup>)</td><td>O(1)</td><td>yes</td></tr>
<tr><td class='al'>backtracking</td><td>Θ(n)</td><td>Θ(2<sup>n</sup>) nodes (O(n·2<sup>n</sup>))</td><td>O(n) stack</td><td>yes</td></tr>
<tr><td class='al'>divide_conquer</td><td>Θ(n·2<sup>n/2</sup>)</td><td>Θ(n·2<sup>n/2</sup>)</td><td>Θ(2<sup>n/2</sup>)</td><td>yes</td></tr>
<tr><td class='al'>greedy</td><td>Θ(n log n)</td><td>Θ(n log n)</td><td>Θ(n)</td><td>no</td></tr>
<tr><td class='al'>dynamic_programming</td><td>Θ(nW)</td><td>Θ(nW)</td><td>Θ(nW)</td><td>yes</td></tr>
<tr><td class='al'>dp_numpy</td><td>Θ(nW)</td><td>Θ(nW)</td><td>Θ(nW) bits</td><td>yes</td></tr></table>
<h2>7.2 Pseudo-polynomial: why O(nW) is not polynomial</h2>
<p>The input size is the number of bits needed to write the instance: about n·(log w<sub>max</sub> + log v<sub>max</sub>) + log W. The capacity W is
written with only b = ⌈log<sub>2</sub> W⌉ bits, so nW = n·2<sup>b</sup> is <b>exponential in the size of W</b>. DP is polynomial only if the numbers are
written in unary, or bounded by a polynomial in n. On the Hard level weights go up to 10<sup>6</sup>, so W ≈ 2.6·10<sup>5</sup>·n even though each weight needs only
20 bits. Adding one bit to the weights doubles W, and so doubles the DP time and memory, while the input grows by only n bits. This is why DP is easy on
Easy/Medium (W ≤ 7.5·10<sup>4</sup>) and defeated by Hard even for small n:</p>
<table><tr><th>n</th><th>W</th><th>n·W cells</th><th>list DP memory</th><th>list DP time (measured rate)</th><th>dp_numpy memory</th><th>dp_numpy time (measured rate)</th></tr>{hard_rows}</table>
<p>The measured rates ({rate_py:.1e} cells/s for the list DP, {rate_np:.1e} cells/s for dp_numpy, on Medium n = 500) predict about {Wh['100'] * 100 / rate_np:.1f} s
for dp_numpy at n = 100; we measured {np100:.1f} s, so the extrapolation holds. With dp_numpy the time would stay acceptable even at n = 1000
(about {Wh['1000'] * 1000 / rate_np:.0f} s), so on the Hard level the real wall is <b>memory</b> (the decision table), not time.</p>
<h2>7.3 Predicted vs measured growth</h2>
<p>We fitted log<sub>2</sub>(time) = a·n + b on the Easy + Medium measurements, i.e. time ≈ c·base<sup>n</sup> with base = 2<sup>a</sup>.</p>
<table><tr><th>algorithm</th><th>theory</th><th>measured base</th><th>c (s)</th><th>predicted at n = 35</th><th>predicted at n = 100</th></tr>{expo_rows}</table>
{FIG('growth_fit', 'Measured times and fitted exponential curves')}
<ul><li><b>Brute force:</b> base {F['brute_force']['base']:.3f} ≈ 2, exactly Θ(2<sup>n</sup>), which confirms the O(1) Gray-code update (the naive version would add a
factor n). The fit predicts about {pred('brute_force', 35):,.0f} s at n = 35, above 1800 s, consistent with the recorded TIMEOUT at Medium n = 35.</li>
<li><b>Backtracking:</b> base {F['backtracking']['base']:.3f} &lt; 2, because the feasibility test cuts branches whose weight already exceeds W. Pruning is stronger on
Medium (ρ = 0.3) than on Easy (ρ = 0.5), which is why n = 35 still finished (about 513 s) while brute force did not. Each node is a Python function
call, more expensive than one Gray-code step, so the constant c is higher.</li>
<li><b>Divide &amp; conquer:</b> base {F['divide_conquer']['base']:.3f} vs √2 = 1.414. The extra comes from the factor n in n·2<sup>n/2</sup>, the sort
(log factor), creating about 2<sup>n/2</sup> Python tuples (allocation, garbage collection), and cache misses once the list no longer fits in cache.</li>
<li><b>DP (list):</b> log-log slope {F['dynamic_programming']['loglog_slope']:.2f} vs 2 in theory (n·W with W ∝ n). The surplus is memory traffic: n lists of W+1
references are allocated (the take table reaches hundreds of MB), and allocation and cache effects grow faster than the arithmetic.</li>
<li><b>Greedy:</b> log-log slope {F['greedy']['loglog_slope']:.2f} ≈ 1 (n log n with a tiny log factor); at the microsecond scale constant overheads dominate.</li></ul>
<p>General sources of the gap between theory and measurement: Python interpretation (tens of ns per elementary step, against about 1 ns in C++ —
compare the ×{rate_np / rate_py:.0f} of dp_numpy), constant factors, cache and memory allocation, and pruning that depends on the instance (backtracking).</p>""")

# 8 ---------------------------------------------------------------------------
A(f"""<h1>8. Real runtime of main()</h1>
<p><code>main()</code> reads level, n, seed, algorithm and the time and memory limits, generates the instance, runs the algorithm(s) through the protected runner,
verifies and prints the results and the time split.</p>
{CAPT('main_easy_all', 'Capture 3 – python main.py --level easy --n 20 --seed 1 --algo all')}
{CAPT('main_hard_all', 'Capture 4 – python main.py --level hard --n 100 --seed 1 --algo all --time-limit 20 --mem-limit-mb 1024')}
{CAPT('main_hard_subset_greedy', 'Capture 5 – greedy on the largest Hard instance (n = 1000, subset-sum)')}
<table><tr><th>run</th><th>(a) generation</th><th>(b) algorithm execution</th><th>(c) verification + output</th><th>total</th></tr>
<tr><td>Easy n=20, all 6 algorithms</td><td>0.06 ms</td><td>4.81 s</td><td>0.21 ms</td><td>4.81 s</td></tr>
<tr><td>Hard n=100, all 6 algorithms</td><td>0.10 ms</td><td>68.24 s</td><td>0.16 ms</td><td>68.24 s</td></tr>
<tr><td>Hard n=1000, greedy</td><td>0.54 ms</td><td>0.52 s</td><td>0.09 ms</td><td>0.52 s</td></tr></table>
<p><b>Which part dominates?</b> Always (b). Generation is O(n) and verification is O(n) per algorithm; both stay below a millisecond. Note that (b) is
much larger than the algorithm times printed on each line: on Easy the six algorithms need about 0.46 s together but (b) = 4.8 s, and greedy at
n = 1000 needs 0.2 ms but (b) = 0.52 s. The difference is the cost of the protection: starting a fresh Python process (about 0.3–0.5 s on Windows),
sending the instance through a pipe, and repeating short runs 5 times for the median. On Hard, (b) is dominated by waiting for the limits
(3 × 20 s TIMEOUT) and by dp_numpy (6.3 s).</p>""")

# 9 ---------------------------------------------------------------------------
A(f"""<h1>9. Conclusion — which algorithm for which level?</h1>
<table><tr><th>level</th><th>choice</th><th>why</th></tr>
<tr><td>Easy (n ≤ 30, W ≤ 400)</td><td><b>DP</b> (or D&amp;C)</td><td class='l'>Exact in under 1 ms. Brute force and backtracking are exact too but already need minutes at n = 30 (547 s and 352 s); D&amp;C solves n = 30 in 0.19 s.</td></tr>
<tr><td>Medium (n ≤ 500, W ≤ 7.5·10<sup>4</sup>)</td><td><b>DP</b> (dp_numpy best)</td><td class='l'>W stays small, so Θ(nW) is cheap: 9.7 s (list) / 0.04 s (NumPy) at n = 500, while every exponential method fails from n = 35–50. Greedy is within 0.02–2 % but not exact.</td></tr>
<tr><td>Hard (W up to 2.6·10<sup>8</sup>)</td><td><b>dp_numpy</b> for n = 100; <b>greedy</b> beyond</td><td class='l'>Exponential methods are hopeless (years) and the list DP needs at least {dp_mem_gb(100):.0f} GB. dp_numpy gives the exact optimum at n = 100 in about {np100:.1f} s (greedy is {gap_strong_100:.2f} % / {gap_subset_100:.3f} % below it). For n ≥ 200 the memory wall hits, and greedy (sub-millisecond, gap at most {gap_hard_strong_ub:.2f} % strong / {gap_hard_subset_ub:.3f} % subset-sum by the LP bound) is the practical choice. Next steps: branch and bound with the LP bound, or a DP that keeps only O(W) memory and rebuilds the solution by divide &amp; conquer (Hirschberg-style).</td></tr></table>
<p>The experiments match the theory: exponential algorithms are limited by n (2<sup>n</sup> vs 2<sup>n/2</sup> explains why D&amp;C reaches n = 40 instead of 30),
DP is limited by W (pseudo-polynomial), and greedy is limited only by its lack of a guarantee.</p>""")

# appendix --------------------------------------------------------------------
A("<h1>Appendix — console captures</h1><p>All captures are produced by <code>capture.py</code>, which runs the command and renders its exact console output.</p>")
k = 6
items = [("run_hard", "python run_hard.py 120 1024 (driver of the whole Hard benchmark, 125 s)"),
         ("summary_easy", "Summary of results_easy.csv"), ("summary_medium", "Summary of results_medium.csv"),
         ("summary_hard_strong", "Summary of results_hard_strong.csv"), ("summary_hard_subset", "Summary of results_hard_subset.csv"),
         ("dp_vs_W", "python dp_vs_W.py")]
items += [(f"bench_hard_{t}_{a}", f"Hard benchmark log – {t} – {a}") for t in ("strong", "subset")
          for a in ("brute_force", "backtracking", "divide_conquer", "greedy", "dynamic_programming", "dp_numpy")]
for name, cap in items:
    if os.path.exists(f"report/captures/{name}.png"):
        A(CAPT(name, f"Capture {k} – {cap}", "92%"))
        k += 1
A("</body></html>")
open("report/rapport.html", "w", encoding="utf-8").write("\n".join(H))
print("report/rapport.html written", sum(len(x) for x in H) // 1024, "KB")
