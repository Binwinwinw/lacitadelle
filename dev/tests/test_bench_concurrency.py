"""Tests unitaires du benchmark de concurrence (sans serveur HTTP)."""

import sys
import threading
import time
from pathlib import Path
from unittest.mock import patch

TESTS_DIR = Path(__file__).resolve().parent
if str(TESTS_DIR.parent / "tools") not in sys.path:
    sys.path.insert(0, str(TESTS_DIR.parent / "tools"))

import bench_concurrency  # noqa: E402


def test_compute_stats_vide_retourne_zéros():
    stats = bench_concurrency.compute_stats([])
    assert stats == {
        "min": 0.0,
        "max": 0.0,
        "mean": 0.0,
        "median": 0.0,
        "p95": 0.0,
    }


def test_compute_stats_unique_valeur():
    stats = bench_concurrency.compute_stats([0.250])
    assert stats["min"] == 0.250
    assert stats["max"] == 0.250
    assert stats["mean"] == 0.250
    assert stats["median"] == 0.250
    assert stats["p95"] == 0.250


def test_compute_stats_plusieurs_valeurs():
    stats = bench_concurrency.compute_stats([0.1, 0.2, 0.3, 0.4, 0.5])
    assert stats["min"] == 0.1
    assert stats["max"] == 0.5
    assert abs(stats["mean"] - 0.3) < 1e-9
    assert stats["median"] == 0.3
    # nearest-rank p95 sur 5 valeurs : rang ceil(0.95*5)=5 → 0.5
    assert stats["p95"] == 0.5


def test_run_benchmark_tous_échouent():
    def fetch_échoue(url, timeout):
        raise OSError("connexion refusée")

    result = bench_concurrency.run_benchmark(
        "http://127.0.0.1:1", concurrency=4, total_requests=20, fetch=fetch_échoue
    )
    assert result.total == 20
    assert result.ok == 0
    assert result.failed == 20
    assert result.min_s == 0.0
    assert result.max_s == 0.0


def test_run_benchmark_tous_réussissent():
    def fetch_ok(url, timeout):
        return 0.010

    result = bench_concurrency.run_benchmark(
        "http://127.0.0.1:1", concurrency=4, total_requests=20, fetch=fetch_ok
    )
    assert result.total == 20
    assert result.ok == 20
    assert result.failed == 0
    assert result.min_s == 0.010
    assert result.max_s == 0.010
    assert abs(result.mean_s - 0.010) < 1e-9


def test_semaphore_limite_la_concurrence():
    actif = 0
    max_actif = 0
    verrou = threading.Lock()
    barrier = threading.Barrier(4)
    sorties = []

    def fetch_concurrents(url, timeout):
        nonlocal actif, max_actif
        barrier.wait()  # lancer tous les workers en même temps
        with verrou:
            actif += 1
            max_actif = max(max_actif, actif)
        time.sleep(0.05)
        with verrou:
            actif -= 1
            sorties.append(url)
        return 0.010

    result = bench_concurrency.run_benchmark(
        "http://127.0.0.1:1",
        concurrency=4,
        total_requests=8,
        fetch=fetch_concurrents,
    )
    assert result.ok == 8
    assert result.failed == 0
    assert len(sorties) == 8
    # Le semaphore de 4 doit empêcher plus de 4 appels simultanés.
    assert max_actif <= 4, f"Concurence réelle {max_actif} dépasse la limite 4"


def test_run_benchmark_respecte_le_total():
    compteur = {"n": 0}
    verrou = threading.Lock()

    def fetch_compte(url, timeout):
        with verrou:
            compteur["n"] += 1
        return 0.001

    result = bench_concurrency.run_benchmark(
        "http://127.0.0.1:1", concurrency=3, total_requests=7, fetch=fetch_compte
    )
    assert result.ok == 7
    assert compteur["n"] == 7


if __name__ == "__main__":
    import traceback

    tests = [
        test_compute_stats_vide_retourne_zéros,
        test_compute_stats_unique_valeur,
        test_compute_stats_plusieurs_valeurs,
        test_run_benchmark_tous_échouent,
        test_run_benchmark_tous_réussissent,
        test_semaphore_limite_la_concurrence,
        test_run_benchmark_respecte_le_total,
    ]
    échecs = 0
    for test in tests:
        try:
            test()
            print(f"OK {test.__name__}")
        except Exception:  # noqa: BLE001
            échecs += 1
            print(f"ÉCHEC {test.__name__}")
            traceback.print_exc()
    print(f"\n{len(tests) - échecs}/{len(tests)} tests réussis")
    sys.exit(1 if échecs else 0)
