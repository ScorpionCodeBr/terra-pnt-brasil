"""Testes unitários para simulations.farol_resilience."""
from __future__ import annotations

import unittest

from simulations.farol_resilience import evaluate_n_minus_k


class FarolResilienceTests(unittest.TestCase):
    def test_rede_redundante_mantem_cobertura_em_n_minus_1_e_cai_em_n_minus_2(self) -> None:
        # 4 estações próximas cobrindo 2 pontos de demanda
        stations = [(0.0, 0.0), (10.0, 0.0), (0.0, 10.0), (10.0, 10.0)]
        points = [(5.0, 5.0), (4.0, 4.0)]
        res = evaluate_n_minus_k(stations, points, radius_km=20.0, min_stations=3, max_k=2)

        by_k = {lvl["k_failed"]: lvl["worst_coverage_fraction"] for lvl in res["levels"]}
        self.assertEqual(by_k[0], 1.0)
        self.assertEqual(by_k[1], 1.0)
        self.assertEqual(by_k[2], 0.0)
        self.assertEqual(len(res["sha256"]), 64)

    def test_valida_parametros(self) -> None:
        with self.assertRaises(ValueError):
            evaluate_n_minus_k([], [(0.0, 0.0)], radius_km=10.0)
        with self.assertRaises(ValueError):
            evaluate_n_minus_k([(0.0, 0.0)], [(0.0, 0.0)], radius_km=0.0)
        with self.assertRaises(ValueError):
            evaluate_n_minus_k([(0.0, 0.0)], [(0.0, 0.0)], radius_km=10.0, max_k=1)


if __name__ == "__main__":
    unittest.main()
