"""Benchmark de concurrence pour le proxy La Citadelle.

Lance N requêtes HTTP concurrentes vers une URL cible et calcule des
statistiques de temps de réponse (min, max, moyenne, médiane, p95).

Destiné à mesurer la capacité du proxy mono-thread sous charge simulée,
avant tout choix de stratégie serveur (GO 14-CONCURRENCE).
"""

from __future__ import annotations

import math
import statistics
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Callable


@dataclass(frozen=True)
class BenchResult:
    """Résultat agrégé d'un benchmark de concurrence."""

    total: int
    ok: int
    failed: int
    min_s: float
    max_s: float
    mean_s: float
    median_s: float
    p95_s: float
    requests_per_second: float


def _percentile(sorted_values: list[float], pct: float) -> float:
    """Retourne le percentile pct (0-100) d'une liste triée (méthode nearest-rank)."""
    if not sorted_values:
        return 0.0
    rank = max(1, min(len(sorted_values), int(math.ceil(pct / 100 * len(sorted_values)))))
    return sorted_values[rank - 1]


def compute_stats(durations_s: list[float]) -> dict[str, float]:
    """Calcule les statistiques d'une liste de durées en secondes.

    Fonction pure, testable sans serveur HTTP.
    """
    if not durations_s:
        return {
            "min": 0.0,
            "max": 0.0,
            "mean": 0.0,
            "median": 0.0,
            "p95": 0.0,
        }
    sorted_durations = sorted(durations_s)
    return {
        "min": sorted_durations[0],
        "max": sorted_durations[-1],
        "mean": statistics.fmean(durations_s),
        "median": statistics.median(sorted_durations),
        "p95": _percentile(sorted_durations, 95),
    }


def _fetch_once(url: str, timeout: float) -> float:
    """Effectue une requête GET et retourne sa durée en secondes.

    Lève urllib.error.URLError en cas d'échec.
    """
    start = time.monotonic()
    with urllib.request.urlopen(url, timeout=timeout) as response:
        response.read()
    return time.monotonic() - start


def run_benchmark(
    url: str,
    concurrency: int = 10,
    total_requests: int = 100,
    timeout: float = 10.0,
    fetch: Callable[[str, float], float] = _fetch_once,
) -> BenchResult:
    """Lance total_requests requêtes GET avec un niveau de concurrence donné.

    `fetch` est injectable pour les tests unitaires (pas de serveur requis).
    """
    durations: list[float] = []
    errors: int = 0
    lock = threading.Lock()
    semaphore = threading.Semaphore(concurrency)
    counter = [0]

    def worker() -> None:
        nonlocal errors
        while True:
            with lock:
                idx = counter[0]
                counter[0] += 1
                if idx >= total_requests:
                    return
            with semaphore:
                try:
                    duration = fetch(url, timeout)
                    with lock:
                        durations.append(duration)
                except (urllib.error.URLError, OSError, ValueError):
                    with lock:
                        errors += 1

    threads = [threading.Thread(target=worker, daemon=True) for _ in range(concurrency)]
    wall_start = time.monotonic()
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    wall_elapsed = time.monotonic() - wall_start

    ok = len(durations)
    stats = compute_stats(durations)
    # requests_per_second sur la fenêtre mur d'exécution (requêtes terminées / s)
    rps = (ok / wall_elapsed) if wall_elapsed > 0 else 0.0
    return BenchResult(
        total=total_requests,
        ok=ok,
        failed=errors,
        min_s=stats["min"],
        max_s=stats["max"],
        mean_s=stats["mean"],
        median_s=stats["median"],
        p95_s=stats["p95"],
        requests_per_second=rps,
    )


def main(argv: list[str] | None = None) -> int:
    import sys

    url = "http://127.0.0.1:8081/login.html"
    concurrency = 10
    total_requests = 100
    args = argv if argv is not None else sys.argv[1:]
    i = 0
    while i < len(args):
        if args[i] == "--url" and i + 1 < len(args):
            url = args[i + 1]
            i += 2
        elif args[i] == "--concurrency" and i + 1 < len(args):
            concurrency = int(args[i + 1])
            i += 2
        elif args[i] == "--total" and i + 1 < len(args):
            total_requests = int(args[i + 1])
            i += 2
        else:
            print(f"Argument inconnu : {args[i]}", file=sys.stderr)
            return 2

    result = run_benchmark(url, concurrency, total_requests)
    print(f"URL : {url}")
    print(f"Concurrence : {concurrency}, Requêtes : {total_requests}")
    print(f"OK : {result.ok}, Échecs : {result.failed}")
    print(f"min={result.min_s:.3f}s max={result.max_s:.3f}s "
          f"moyenne={result.mean_s:.3f}s médiane={result.median_s:.3f}s "
          f"p95={result.p95_s:.3f}s")
    print(f"≈ {result.requests_per_second:.1f} requêtes/s")
    return 0 if result.failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
