"""Relatório comparativo consolidado de custo, ciclo de vida e cobertura do Farol.

Reaproveita diretamente as funções de sensibilidade de ``simulations.farol_sim``
sem inventar premissas novas nem misturar moedas: todas as referências externas
permanecem rotuladas explicitamente com suas premissas originais.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from typing import Any

from simulations.farol_sim import (
    coverage_diminishing_returns_sensitivity,
    eloran_cost_sensitivity,
    lifecycle_cost_sensitivity,
)


def _canonical_sha256(payload: dict[str, Any]) -> str:
    """Calcula SHA-256 determinístico do payload JSON canônico."""
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def build_comparative_report(
    station_counts: tuple[int, ...] = (20, 31, 54),
    years: int = 20,
    discount_rates: tuple[float, ...] = (0.0, 0.03, 0.06, 0.10),
) -> dict[str, Any]:
    """Gera um dicionário auditável comparando custo, VPL e retorno marginal de cobertura."""
    if not station_counts or any(s <= 0 for s in station_counts):
        raise ValueError("station_counts deve conter apenas inteiros positivos")
    if years <= 0:
        raise ValueError("years deve ser um inteiro positivo")
    if not discount_rates or any(r < 0.0 for r in discount_rates):
        raise ValueError("discount_rates deve conter apenas taxas não negativas")

    cost_rows = eloran_cost_sensitivity(station_counts=station_counts, years=years)
    lifecycle = lifecycle_cost_sensitivity(
        station_counts=station_counts,
        discount_rates=discount_rates,
        years=years,
        phased_stations=station_counts[len(station_counts) // 2],
    )
    diminishing = coverage_diminishing_returns_sensitivity()

    core: dict[str, Any] = {
        "schema_version": 1,
        "parameters": {
            "station_counts": list(station_counts),
            "years": years,
            "discount_rates": list(discount_rates),
        },
        "caveat": (
            "Valores de custo refletem referências estrangeiras publicadas "
            "(GBP 2020, Europa) e NÃO representam orçamento brasileiro. "
            "Curvas de cobertura assumem premissas geométricas declaradas."
        ),
        "eloran_cost": cost_rows,
        "lifecycle": lifecycle,
        "coverage_diminishing_returns": diminishing,
    }
    return {**core, "sha256": _canonical_sha256(core)}


def render_markdown(report: dict[str, Any]) -> str:
    """Formata o relatório comparativo em Markdown legível."""
    params = report["parameters"]
    lines = [
        "# Relatório Comparativo — Farol",
        "",
        f"> **Aviso:** {report['caveat']}",
        "",
        f"- **Estações avaliadas:** {', '.join(str(s) for s in params['station_counts'])}",
        f"- **Horizonte:** {params['years']} anos",
        f"- **Taxas de desconto:** {', '.join(f'{r * 100:.0f}%' for r in params['discount_rates'])}",
        f"- **SHA-256 canônico:** `{report['sha256']}`",
        "",
        "## Custo de Referência por Contagem de Estações (eLoran)",
        "",
    ]

    rows = report["eloran_cost"]
    if rows:
        keys = list(rows[0].keys())
        lines.append("| " + " | ".join(keys) + " |")
        lines.append("| " + " | ".join("---" for _ in keys) + " |")
        for row in rows:
            vals = [str(row.get(k, "")) for k in keys]
            lines.append("| " + " | ".join(vals) + " |")
    else:
        lines.append("_Sem linhas de custo para os parâmetros fornecidos._")

    lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gera relatório comparativo consolidado do Farol (JSON ou Markdown)."
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Formato de saída (padrão: markdown).",
    )
    parser.add_argument(
        "--stations",
        default="20,31,54",
        help="Lista de contagens de estações separadas por vírgula (padrão: 20,31,54).",
    )
    parser.add_argument(
        "--years",
        type=int,
        default=20,
        help="Horizonte de análise em anos (padrão: 20).",
    )
    args = parser.parse_args(argv)

    try:
        counts = tuple(int(part.strip()) for part in args.stations.split(",") if part.strip())
        report = build_comparative_report(station_counts=counts, years=args.years)
    except ValueError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2

    if args.format == "json":
        print(json.dumps(report, indent=2, sort_keys=True, ensure_ascii=False))
    else:
        print(render_markdown(report))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
