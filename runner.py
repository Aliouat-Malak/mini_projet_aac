"""Step 5: run one algorithm in a child process (timeout, memory guard, median)."""
import multiprocessing as mp  #باش نشغلو Algorithm في process منفصلة.
import statistics
import sys
import time

try:                                  # not available on Windows
    import resource
except ImportError:
    resource = None

from algorithms import ALGORITHMS


def _peak_memory_mb(): #تقيس أعلى memory استعملها الـ process الحالية، وترجعها بالـ MB
    """Peak memory of the current process, in MB (-1 if unknown)."""
    if resource is not None:                     # Linux / macOS
        kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return kb / (1024 * 1024) if sys.platform == "darwin" else kb / 1024
    try:                                         # Windows: pip install psutil
        import psutil
        return psutil.Process().memory_info().peak_wset / (1024 * 1024)
    except Exception:
        return -1.0

def _worker(conn, algo_name, weights, values, W, mem_limit_mb):
    """Runs in a child process. Sends one result dict through the pipe."""
    try:
        if mem_limit_mb and resource is not None:       # memory guard
            limit = mem_limit_mb * 1024 * 1024
            try:
                resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
            except (ValueError, OSError):
                pass
        if mem_limit_mb:                                 # read by dp_numpy
            import os
            os.environ["KNAPSACK_MEM_LIMIT_MB"] = str(mem_limit_mb)
        func = ALGORITHMS[algo_name]

        times = []
        t0 = time.perf_counter()
        value, items = func(weights, values, W)
        times.append(time.perf_counter() - t0)
        if times[0] < 1.0:                  # short run: repeat, take median
            for _ in range(4):
                t0 = time.perf_counter()
                func(weights, values, W)
                times.append(time.perf_counter() - t0)

        conn.send({"status": "OK", "value": value, "items": items,
                   "time": statistics.median(times),
                   "peak_mem_mb": _peak_memory_mb()})
    except MemoryError:
        conn.send({"status": "MEMOUT"})
    finally:
        conn.close()


def run_with_timeout(algo_name, weights, values, W,
                     time_limit=1800.0, mem_limit_mb=2048):
    """Run one algorithm in a separate process.
    Returns a dict with status OK / TIMEOUT / MEMOUT."""
    ctx = mp.get_context("spawn")                # same behaviour on all OS
    recv_end, send_end = ctx.Pipe(duplex=False)
    p = ctx.Process(target=_worker,
                    args=(send_end, algo_name, weights, values, W,
                          mem_limit_mb))
    p.start()
    send_end.close()

    # Wait at most time_limit s. Every 50 ms we also check the child's memory:
    # 'resource' does not exist on Windows, so this polling is the memory guard
    # that works on every OS (child killed -> MEMOUT).
    try:
        import psutil
        child = psutil.Process(p.pid)
    except Exception:
        child = None
    limit = mem_limit_mb * 1024 * 1024 if mem_limit_mb else None
    deadline = time.perf_counter() + time_limit
    res = None
    while res is None:
        left = deadline - time.perf_counter()
        if left <= 0:
            res = {"status": "TIMEOUT"}
            p.terminate()                        # kill the child
            break
        if recv_end.poll(min(0.05, left)):
            try:
                res = recv_end.recv()
            except EOFError:                     # child killed (out of memory)
                res = {"status": "MEMOUT"}
            break
        if child is not None and limit:
            try:
                if child.memory_info().rss > limit:
                    res = {"status": "MEMOUT"}
                    p.terminate()
            except Exception:
                pass
    p.join()
    recv_end.close()
    return res