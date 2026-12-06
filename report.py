"""Step 7: tables (mean/min/max) and log-scale plots from results.csv."""
import csv
import statistics


def _load(csv_path):
    """Rows of the CSV; the Hard level is split by instance type
    (level 'hard/strong' or 'hard/subset') so the two are never mixed."""
    with open(csv_path) as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        if r["level"] == "hard" and r.get("hard_type"):
            r["level"] = "hard/" + r["hard_type"]
    return rows


def summarize(csv_path):
    """Print mean [min, max] of the time per (level, algorithm, n),
    and the largest n solved."""
    rows = _load(csv_path)
    groups = {}
    for r in rows:
        groups.setdefault((r["level"], r["algorithm"], int(r["n"])),
                          []).append(r)
    largest = {}
    for level in ("easy", "medium", "hard", "hard/strong", "hard/subset"):
        keys = sorted(k for k in groups if k[0] == level)
        if not keys:
            continue
        print(f"\n=== {level.upper()} ===")
        for (_, algo, n) in keys:
            g = groups[(level, algo, n)]
            ok = [float(r["time_s"]) for r in g if r["status"] == "OK"]
            bad = [r["status"] for r in g if r["status"] != "OK"]
            if bad:
                cell = bad[0]
            else:
                cell = (f"mean={statistics.mean(ok):.3g}s  "
                        f"min={min(ok):.3g}  max={max(ok):.3g}")
                largest[(level, algo)] = n
            print(f"{algo:18s} n={n:<4d} {cell}")
    print("\nLargest n solved:")
    for (level, algo), n in sorted(largest.items()):
        print(f"  {level:11s} {algo:18s} n={n}")


def plot_results(csv_path, out_png="runtime_vs_n.png"):
    """Runtime vs n, one panel per level, log-scale y axis."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    rows = _load(csv_path)
    levels = [lv for lv in ("easy", "medium", "hard", "hard/strong", "hard/subset")
              if any(r["level"] == lv for r in rows)]
    fig, axes = plt.subplots(1, len(levels), figsize=(5 * len(levels), 4),
                             squeeze=False)
    for ax, level in zip(axes[0], levels):
        for algo in sorted({r["algorithm"] for r in rows}):
            pts = {}
            for r in rows:
                if (r["level"], r["algorithm"], r["status"]) == \
                        (level, algo, "OK"):
                    pts.setdefault(int(r["n"]), []).append(float(r["time_s"]))
            if pts:
                ns = sorted(pts)
                ax.plot(ns, [statistics.mean(pts[n]) for n in ns],
                        marker="o", label=algo)
        ax.set_yscale("log")
        ax.set_xlabel("n")
        ax.set_ylabel("time (s)")
        ax.set_title(level)
        if ax.get_legend_handles_labels()[0]:     # only if something is drawn
            ax.legend()
        ax.grid(True, which="both", alpha=0.3)
    fig.tight_layout()
    fig.savefig(out_png, dpi=150)
    print("plot saved to", out_png)