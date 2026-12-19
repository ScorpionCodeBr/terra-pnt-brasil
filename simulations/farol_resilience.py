"""Avaliador geométrico de resiliência N-1 / N-2 para rede terrestre de PNT (Farol).

Modela um conjunto de pontos de demanda cobertos por estações transmissoras e
mede, sob perda simultânea de até ``k`` estações (pior caso determinístico ou
exato para ``k <= 2``), qual fração dos pontos ainda mantém pelo menos
``min_stations`` estações visíveis (ex.: 3 para fixação 2D básica).
"""
from __future__ import annotations

import hashlib
import itertools
import json
import math
from typing import Any


def _canonical_sha256(payload: dict[str, Any]) -> str:
    raw = json.dumps(
        payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def evaluate_n_minus_k(
    stations: list[tuple[float, float]],
    demand_points: list[tuple[float, float]],
    radius_km: float,
    *,
    min_stations: int = 3,
    max_k: int = 2,
) -> dict[str, Any]:
    """Calcula a cobertura de pior caso para falhas simultâneas ``k = 0..max_k``."""
    if not stations or not demand_points:
        raise ValueError("stations e demand_points não podem ser vazios")
    if radius_km <= 0:
        raise ValueError("radius_km deve ser positivo")
    if min_stations <= 0:
        raise ValueError("min_stations deve ser positivo")
    if max_k < 0 or max_k >= len(stations):
        raise ValueError("max_k deve estar em [0, len(stations) - 1]")

    # Pré-calcula, para cada ponto de demanda, o bitmask de estações que o alcançam.
    n_pts = len(demand_points)
    point_masks: list[int] = []
    for px, py in demand_points:
        mask = 0
        for idx, (sx, sy) in enumerate(stations):
            if math.hypot(px - sx, py - sy) <= radius_km:
                mask |= 1 << idx
        point_masks.append(mask)

    levels: list[dict[str, Any]] = []
    all_bits = (1 << len(stations)) - 1
    for k in range(max_k + 1):
        worst_covered = n_pts + 1
        worst_combo: tuple[int, ...] = ()
        for dropped in itertools.combinations(range(len(stations)), k):
            drop_mask = 0
            for idx in dropped:
                drop_mask |= 1 << idx
            active_mask = all_bits ^ drop_mask
            covered = sum(
                1 for pm in point_masks if (pm & active_mask).bit_count() >= min_stations
            )
            if covered < worst_covered:
                worst_covered = covered
                worst_combo = dropped
        levels.append({
            "k_failed": k,
            "worst_covered_points": worst_covered,
            "total_points": n_pts,
            "worst_coverage_fraction": round(worst_covered / n_pts, 6),
            "worst_dropped_indices": list(worst_combo),
        })

    core: dict[str, Any] = {
        "schema_version": 1,
        "station_count": len(stations),
        "demand_point_count": n_pts,
        "radius_km": radius_km,
        "min_stations": min_stations,
        "levels": levels,
    }
    return {**core, "sha256": _canonical_sha256(core)}
