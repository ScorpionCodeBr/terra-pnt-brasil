"""Testes unitários para simulations.farol_report."""

from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stdout

from simulations.farol_report import (
    build_comparative_report,
    main,
    render_markdown,
)


class FarolReportTests(unittest.TestCase):
    def test_build_report_is_deterministic_with_sha256(self) -> None:
        r1 = build_comparative_report(station_counts=(20, 31), years=15)
        r2 = build_comparative_report(station_counts=(20, 31), years=15)
        self.assertEqual(r1["sha256"], r2["sha256"])
        self.assertEqual(len(r1["sha256"]), 64)
        self.assertEqual(r1["parameters"]["station_counts"], [20, 31])
        self.assertEqual(r1["parameters"]["years"], 15)
        self.assertEqual(len(r1["eloran_cost"]), 2)

    def test_invalid_inputs_raise_value_error(self) -> None:
        with self.assertRaises(ValueError):
            build_comparative_report(station_counts=())
        with self.assertRaises(ValueError):
            build_comparative_report(station_counts=(20, 0))
        with self.assertRaises(ValueError):
            build_comparative_report(years=0)
        with self.assertRaises(ValueError):
            build_comparative_report(discount_rates=(-0.01,))

    def test_render_markdown_contains_caveat_and_hash(self) -> None:
        report = build_comparative_report(station_counts=(20, 31))
        md = render_markdown(report)
        self.assertIn("# Relatório Comparativo — Farol", md)
        self.assertIn(report["sha256"], md)
        self.assertIn("NÃO representam orçamento brasileiro", md)

    def test_cli_json_and_error_exit_code(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["--format", "json", "--stations", "20,31", "--years", "10"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertEqual(parsed["parameters"]["station_counts"], [20, 31])
        self.assertEqual(parsed["parameters"]["years"], 10)

        err_rc = main(["--stations", "abc"])
        self.assertEqual(err_rc, 2)


if __name__ == "__main__":
    unittest.main()
