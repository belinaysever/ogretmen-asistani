"""Rapor §8a: n, ortalama/medyan, oran, belirsizlik (güven aralığı) birlikte raporlanır."""
import math
import random
from collections.abc import Callable, Sequence
from statistics import mean, median


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Oran için %95 Wilson güven aralığı (küçük örneklemde normal yaklaşımdan güvenilir)."""
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    payda = 1 + z * z / n
    merkez = (p + z * z / (2 * n)) / payda
    yari = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / payda
    return (max(0.0, merkez - yari), min(1.0, merkez + yari))


def bootstrap(degerler: Sequence[float], fn: Callable = mean, tekrar: int = 2000,
              tohum: int = 7) -> tuple[float, float]:
    """İstatistik için %95 yüzdelik bootstrap güven aralığı."""
    if len(degerler) < 2:
        return (float("nan"), float("nan"))
    rnd = random.Random(tohum)
    orn = sorted(fn(rnd.choices(degerler, k=len(degerler))) for _ in range(tekrar))
    return (orn[int(0.025 * tekrar)], orn[int(0.975 * tekrar) - 1])


def fark_bootstrap(a: Sequence[float], b: Sequence[float], fn: Callable = mean,
                   tekrar: int = 2000, tohum: int = 7) -> tuple[float, float, float]:
    """İki bağımsız koşul arasındaki fark (a - b) ve %95 güven aralığı."""
    if len(a) < 2 or len(b) < 2:
        return (float("nan"),) * 3
    rnd = random.Random(tohum)
    orn = sorted(fn(rnd.choices(a, k=len(a))) - fn(rnd.choices(b, k=len(b))) for _ in range(tekrar))
    return (fn(a) - fn(b), orn[int(0.025 * tekrar)], orn[int(0.975 * tekrar) - 1])


def eslestirilmis_fark(a: Sequence[float], b: Sequence[float], tekrar: int = 2000,
                       tohum: int = 7) -> tuple[float, float, float]:
    """Aynı öğeler iki koşulda ölçüldüğünde (ör. aynı soru RAG'li/RAG'siz) ortalama fark + %95 GA."""
    farklar = [x - y for x, y in zip(a, b)]
    if len(farklar) < 2:
        return (float("nan"),) * 3
    lo, hi = bootstrap(farklar, mean, tekrar, tohum)
    return (mean(farklar), lo, hi)


def cohen_kappa(r1: Sequence, r2: Sequence, agirlik: str | None = None) -> float:
    """İki değerlendirici arası uyum. agirlik="kuadratik": sıralı puanlar (1-5) için ağırlıklı kappa."""
    if len(r1) != len(r2) or not r1:
        return float("nan")
    kategoriler = sorted(set(r1) | set(r2))
    idx = {c: i for i, c in enumerate(kategoriler)}
    k, n = len(kategoriler), len(r1)
    if k == 1:
        return 1.0
    gozlenen = [[0.0] * k for _ in range(k)]
    for a, b in zip(r1, r2):
        gozlenen[idx[a]][idx[b]] += 1 / n
    satir = [sum(r) for r in gozlenen]
    sutun = [sum(gozlenen[i][j] for i in range(k)) for j in range(k)]

    def w(i, j):
        if agirlik == "kuadratik":
            return ((i - j) / (k - 1)) ** 2
        return 0.0 if i == j else 1.0

    po = sum(w(i, j) * gozlenen[i][j] for i in range(k) for j in range(k))
    pe = sum(w(i, j) * satir[i] * sutun[j] for i in range(k) for j in range(k))
    return 1.0 if pe == 0 else 1 - po / pe


def ozet(degerler: Sequence[float]) -> dict:
    if not degerler:
        return {"n": 0}
    lo, hi = bootstrap(degerler)
    return {"n": len(degerler), "ortalama": round(mean(degerler), 3),
            "medyan": round(median(degerler), 3), "ga95": (round(lo, 3), round(hi, 3))}


def oran(k: int, n: int) -> dict:
    lo, hi = wilson(k, n)
    return {"k": k, "n": n, "oran": round(k / n, 3) if n else None, "ga95": (round(lo, 3), round(hi, 3))}
