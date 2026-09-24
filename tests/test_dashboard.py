import sys
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

# Adiciona o diretório src ao PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from finance_manager import FinanceManager
from dashboard import FinancialDashboard

class TestFinancialDashboard(unittest.TestCase):
    def setUp(self):
        self.manager = FinanceManager()
        self.manager.add_transaction("Salário", 6000.0, "receita", "Rendimento", "10-09-2026")
        self.manager.add_transaction("Aluguel", 2000.0, "despesa", "Moradia", "12-09-2026")
        self.manager.add_transaction("Supermercado", 1000.0, "despesa", "Alimentação", "15-09-2026")
        self.dashboard = FinancialDashboard(self.manager)
        self.temp_dir = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_calcular_kpis(self):
        kpis = self.dashboard.calcular_kpis(self.manager.transactions)
        self.assertEqual(kpis["receitas"], 6000.0)
        self.assertEqual(kpis["despesas"], 3000.0)
        self.assertEqual(kpis["saldo"], 3000.0)
        self.assertAlmostEqual(kpis["taxa_poupanca"], 50.0)
        self.assertAlmostEqual(kpis["comprometimento"], 50.0)

    def test_determinar_status_saude(self):
        titulo, cor, desc = self.dashboard.determinar_status_saude(comprometimento=50.0, saldo=3000.0)
        self.assertIn("BOM", titulo)

        titulo_critico, _, _ = self.dashboard.determinar_status_saude(comprometimento=95.0, saldo=-500.0)
        self.assertIn("CRÍTICO", titulo_critico)

    def test_gerar_dashboard_web(self):
        html_file = os.path.join(self.temp_dir.name, "test_dashboard.html")
        gerado = self.dashboard.gerar_dashboard_web(html_file)
        self.assertTrue(os.path.exists(gerado))
        
        with open(gerado, 'r', encoding='utf-8') as f:
            content = f.read()
            self.assertIn("Dashboard de Saúde Financeira", content)
            self.assertIn("chart.js", content.lower())
            self.assertIn("chartCategorias", content)

if __name__ == '__main__':
    unittest.main(verbosity=2)
