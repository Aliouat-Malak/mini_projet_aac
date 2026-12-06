"""Run a command, save its console output to logs/<name>.txt and render it as a
terminal screenshot report/captures/<name>.png.
Usage: python capture.py <name> <command...>      or   render_text(name, title, text)"""
import os
import subprocess
import sys
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

CAP = "report/captures"
os.makedirs(CAP, exist_ok=True)
os.makedirs("logs", exist_ok=True)


def render_text(name, title, text, max_lines=60):
    lines = text.rstrip("\n").splitlines()
    if len(lines) > max_lines:
        lines = lines[:max_lines // 2] + [f"   ... ({len(lines) - max_lines} lines omitted) ..."] + lines[-max_lines // 2:]
    lines = [l[:118] for l in lines]
    h = 0.5 + 0.165 * (len(lines) + 2)
    width = min(10, max(5.5, 0.072 * max(len(l) for l in lines) + 0.4))
    fig = plt.figure(figsize=(width, h))
    fig.patch.set_facecolor("#1e1e1e")
    ax = fig.add_axes([0, 0, 1, 1]); ax.axis("off"); ax.set_facecolor("#1e1e1e")
    ax.add_patch(plt.Rectangle((0, 1 - 0.32 / h), 1, 0.32 / h, color="#3c3c3c", transform=ax.transAxes))
    for i, c in enumerate(["#ff5f56", "#ffbd2e", "#27c93f"]):
        ax.add_patch(matplotlib.patches.Ellipse((0.15 + i * 0.18, h - 0.16), 0.11, 0.11, color=c,
                                                transform=fig.dpi_scale_trans))
    ax.text(0.5, 1 - 0.16 / h, title, color="#cccccc", ha="center", va="center", fontsize=8,
            family="monospace", transform=ax.transAxes)
    y = 1 - 0.45 / h
    for l in lines:
        col = "#d4d4d4"
        if l.startswith("PS ") or l.startswith("$ "): col = "#4ec9b0"
        if any(k in l for k in ("TIMEOUT", "MEMOUT", "FAIL", "Error")): col = "#f48771"
        if l.rstrip().endswith(" ok") or l.strip() == "OK" or "passed" in l: col = "#89d185"
        ax.text(0.12 / width, y, l, color=col, va="top", fontsize=7.2, family="monospace", transform=ax.transAxes)
        y -= 0.165 / h
    fig.savefig(f"{CAP}/{name}.png", dpi=130, facecolor=fig.get_facecolor())
    plt.close(fig)


def render_long(name, title, text, chunk=58):
    """Render the WHOLE text: split into page-sized parts (name_part1, ...) if long."""
    import glob as _g
    for old in _g.glob(f"{CAP}/{name}.png") + _g.glob(f"{CAP}/{name}_part*.png"):
        os.remove(old)
    lines = text.rstrip("\n").splitlines()
    if len(lines) <= chunk:
        render_text(name, title, text, max_lines=chunk + 5)
        return
    parts = [lines[i:i + chunk] for i in range(0, len(lines), chunk)]
    for k, part in enumerate(parts, 1):
        render_text(f"{name}_part{k:02d}", f"{title}  (part {k}/{len(parts)})", "\n".join(part),
                    max_lines=chunk + 5)


def capture(name, cmd):
    t0 = time.perf_counter()
    p = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       env={**os.environ, "PYTHONUTF8": "1"})
    out = p.stdout + p.stderr
    shown = "PS mini_projet_aac> " + " ".join(c if " " not in c else f'"{c}"' for c in
                                              ["python"] + cmd[1:]) + "\n" + out
    with open(f"logs/{name}.txt", "w", encoding="utf-8") as f:
        f.write(shown)
    render_long(name, f"Windows PowerShell - {name}", shown)
    print(f"[{time.perf_counter() - t0:6.1f}s] captured {name} (exit {p.returncode})")
    return out


if __name__ == "__main__":
    capture(sys.argv[1], [sys.executable] + sys.argv[2:])
