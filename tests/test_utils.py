import os
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from dashboard import FinancialDashboard
from finance_manager import FinanceManager
from main import parse_args, run_headless
from utils import Utils


class TestUtilsExtended(unittest.TestCase):
    def test_validate_amount_rejects_negative_when_disallowed(self):
        ok, _ = Utils.validate_amount("-50.00", allow_negative=False)
        self.assertFalse(ok)

        ok_pos, val = Utils.validate_amount("125.50", allow_negative=False)
        self.assertTrue(ok_pos)
        self.assertAlmostEqual(val, 125.50)

    def test_validate_date_rejects_invalid_format(self):
        ok, _ = Utils.validate_date("2026/99/99")
        self.assertFalse(ok)

    def test_mask_sensitive_data(self):
        self.assertEqual(Utils.mask_sensitive_data("1234567890123456", visible_chars=4), "************3456")
        self.assertEqual(Utils.mask_sensitive_data("1234", visible_chars=4), "1234")

    def test_validate_password_rules(self):
        weak_ok, _ = Utils.validate_password("abc")
        self.assertFalse(weak_ok)

        strong_ok, _ = Utils.validate_password("Secure#2026")
        self.assertTrue(strong_ok)

    def test_calculate_age(self):
        birth = datetime(2000, 6, 15)
        self.assertEqual(Utils.calculate_age(birth, reference_date=datetime(2026, 6, 14)), 25)
        self.assertEqual(Utils.calculate_age(birth, reference_date=datetime(2026, 6, 15)), 26)


class TestSampleDatasetAndHeadlessCLI(unittest.TestCase):
    def test_sample_csv_import_and_headless_report(self):
        repo_root = Path(__file__).parent.parent
        sample_csv = repo_root / "data" / "sample_transactions.csv"
        self.assertTrue(sample_csv.exists(), "data/sample_transactions.csv must exist")

        manager = FinanceManager()
        self.assertTrue(manager.import_from_excel(str(sample_csv)))
        self.assertEqual(len(manager.transactions), 8)

        dashboard = FinancialDashboard(manager)
        kpis = dashboard.calcular_kpis(manager.transactions)
        self.assertAlmostEqual(kpis["receitas"], 7900.0)
        self.assertAlmostEqual(kpis["despesas"], 4600.5)
        self.assertAlmostEqual(kpis["saldo"], 3299.5)

        with tempfile.TemporaryDirectory() as tmp_dir:
            out_html = os.path.join(tmp_dir, "report.html")
            args = parse_args([
                "--import-csv", str(sample_csv),
                "--export-html", out_html,
                "--summary",
            ])
            exit_code = run_headless(args)
            self.assertEqual(exit_code, 0)
            self.assertTrue(os.path.exists(out_html))
            self.assertGreater(os.path.getsize(out_html), 500)


if __name__ == "__main__":
    unittest.main(verbosity=2)
