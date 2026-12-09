import unittest

from cashrunway.engine import Event, cash_path, first_negative, fixture, percentile, simulate


class CashPathTests(unittest.TestCase):
    def test_due_day_flows_reconcile_in_paise(self):
        events = [Event("Invoice", 0, 101), Event("Payroll", 0, -83), Event("Vendor", 1, -46)]
        self.assertEqual(cash_path(events, 27, [0], days=3), [45, -1, -1])
        self.assertEqual(first_negative([-1, 20, -6]), 0)
        self.assertIsNone(first_negative([1, 0, 1]))

    def test_invoices_past_cutoff_are_excluded_but_last_day_counts(self):
        events = [Event("Invoice A", 1, 500), Event("Invoice B", 2, 200), Event("Expense", 2, -10)]
        self.assertEqual(cash_path(events, 0, [1, 1], days=3), [0, 0, 490])

    def test_percentiles_retain_integer_units(self):
        values = [100, -27, 55, -120]
        self.assertEqual([percentile(values, pct) for pct in (10, 50, 90)], [-120, -27, 100])


class SimulationTests(unittest.TestCase):
    def test_default_finishes_positive_on_time_but_stressed_risk_rises(self):
        report = simulate()
        self.assertEqual(report["on_time"]["end_minor"], 5_000_000)
        self.assertIsNone(report["on_time"]["first_negative_date"])
        self.assertEqual(report["typical"]["shortfall_trials"], 112)
        self.assertEqual(report["stress"]["shortfall_trials"], 479)
        self.assertEqual(report["paired_shortfalls"], {"both": 112, "stress_only": 367, "typical_only": 0, "neither": 21})

    def test_seed_reproduces_identical_traces(self):
        self.assertEqual(simulate(trials=50, seed=7), simulate(trials=50, seed=7))

    def test_no_stress_reuses_the_exact_same_paths(self):
        report = simulate(trials=50, extra_delay=0)
        self.assertEqual(report["typical"], report["stress"])
        self.assertEqual(report["paired_shortfalls"]["stress_only"], 0)
        self.assertEqual(report["paired_shortfalls"]["typical_only"], 0)

    def test_no_cash_risk_with_more_than_total_expenses(self):
        total_expenses = -sum(row.amount_minor for row in fixture() if row.amount_minor < 0)
        report = simulate(opening_minor=total_expenses + 1, trials=50, extra_delay=30)
        self.assertGreater(report["stress"]["median_min_minor"], 0)
        self.assertEqual(report["stress"]["shortfall_trials"], 0)

    def test_distribution_and_first_shortfall_accounting(self):
        report = simulate(trials=50, extra_delay=14)
        for side in ("typical", "stress"):
            group = report[side]
            self.assertEqual(group["shortfall_trials"], sum(row["first_shortfalls"] for row in group["weeks"]))
            self.assertLessEqual(group["shortfall_trials"], 50)
            for row in group["weeks"]:
                self.assertLessEqual(row["low"], row["mid"])
                self.assertLessEqual(row["mid"], row["high"])
        self.assertGreaterEqual(report["stress"]["shortfall_trials"], report["typical"]["shortfall_trials"])
        for normal, late in zip(report["typical"]["weeks"], report["stress"]["weeks"]):
            self.assertLessEqual(late["mid"], normal["mid"])

    def test_reject_out_of_range_and_boolean_settings(self):
        for change in ({"trials": 2001}, {"extra_delay": -1}, {"opening_minor": True}, {"seed": "42"}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                simulate(**change)
