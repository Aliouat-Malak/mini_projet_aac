"""Everything to do AFTER run_all.py has finished, in one command:

    python finish.py            # ~45 min: DP-vs-W, captures, figures, both PDFs
    python finish.py --pdf      # only rebuild figures + PDFs (2 min)

Steps:
 1. checks that the benchmark is finished (logs/run_all.log ends with 'finished')
 2. python dp_vs_W.py                         (captured)
 3. main() captures: Hard DP n = 100 (both versions), summary of results.csv
 4. renders the benchmark log as captures (Easy / Medium / Hard)
 5. analysis.py + build_report.py + Edge -> report/Rapport_Knapsack_AAC.pdf
                                            report/Annexe_Knapsack_AAC.pdf
 6. prints how many [pending] placeholders are left (must be 0)
"""
import os
import subprocess
import sys

from capture import capture, render_long

PY = sys.executable
EDGE = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"]


def benchmark_finished():
    if not os.path.exists("logs/run_all.log"):
        return False
    lines = open("logs/run_all.log", encoding="utf-8").read().strip().splitlines()
    return bool(lines) and lines[-1].startswith("finished")


def render_run_log():
    lines = open("logs/run_all.log", encoding="utf-8").read().splitlines()
    head = "PS mini_projet_aac> python run_all.py 1800 1536 2000 10\n"
    for name, test in (("run_all_easy", lambda l: " easy " in l),
                       ("run_all_medium", lambda l: " medium " in l),
                       ("run_all_hard", lambda l: " hard/" in l)):
        sel = [l for l in lines if test(l)]
        render_long(name, f"Windows PowerShell - {name}", head + "\n".join(sel) + "\n" + lines[-1])
        print("rendered", name)


def build_pdfs():
    subprocess.run([PY, "analysis.py"], check=True)
    subprocess.run([PY, "build_report.py"], check=True)
    edge = next((e for e in EDGE if os.path.exists(e)), None)
    if not edge:
        print("Edge not found: open report/rapport.html and report/annexe.html in a browser and Print -> Save as PDF")
        return
    here = os.path.abspath(".")
    for src, dst in (("rapport.html", "Rapport_Knapsack_AAC.pdf"), ("annexe.html", "Annexe_Knapsack_AAC.pdf")):
        subprocess.run([edge, "--headless", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={os.path.join(here, 'report', dst)}",
                        "file:///" + os.path.join(here, "report", src).replace("\\", "/")],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print("written report/" + dst)
    left = open("report/rapport.html", encoding="utf-8").read().count("[pending]") + \
        open("report/rapport.html", encoding="utf-8").read().count(">pending<")
    print(f"[pending] placeholders left in the report: {left}" + ("  -> OK, final version" if left == 0 else
          "  -> benchmark or a step above is not finished"))


if __name__ == "__main__":
    if "--pdf" not in sys.argv:
        if not benchmark_finished():
            sys.exit("run_all.py has not finished yet (see logs/run_all.log). "
                     "If it was stopped, restart it: python run_all.py 1800 1536 2000 10 (it resumes).")
        if not (os.path.exists("results_dp_vs_W.csv") and os.path.exists("report/captures/dp_vs_W.png")):
            capture("dp_vs_W", [PY, "dp_vs_W.py"])
        for name in ("main_hard_dp", "main_hard_dp_items"):
            if os.path.exists(f"logs/{name}.txt"):
                print("already captured:", name)
        if not os.path.exists("logs/main_hard_dp.txt"):
          capture("main_hard_dp", [PY, "knapsack.py", "--level", "hard", "--n", "100", "--seed", "1",
                                 "--algo", "dynamic_prog", "--hard-type", "strong"])
        if not os.path.exists("logs/main_hard_dp_items.txt"):
          capture("main_hard_dp_items", [PY, "knapsack.py", "--level", "hard", "--n", "100", "--seed", "1",
                                       "--algo", "dynamic_prog_items", "--hard-type", "strong"])
        capture("summary", [PY, "knapsack.py", "--summary", "--out", "results.csv"])
        render_run_log()
    import glob
    for f in glob.glob("logs/*.txt"):          # re-render every capture in full
        n = os.path.basename(f)[:-4]
        render_long(n, f"Windows PowerShell - {n}", open(f, encoding="utf-8").read())
    build_pdfs()
