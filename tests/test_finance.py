import sys
import os
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

# Adiciona o diretório src ao PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from finance_manager import FinanceManager
from models import Transacao
from utils import Utils

class TestFinanceManager(unittest.TestCase):
    def setUp(self):
        self.manager = FinanceManager()
        self.temp_dir = tempfile.TemporaryDirectory()
        self.json_file = os.path.join(self.temp_dir.name, "test_financas.json")
        self.excel_file = os.path.join(self.temp_dir.name, "test_export.csv")

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_add_transaction(self):
        result = self.manager.add_transaction(
            description="Salário",
            amount=5000.0,
            transaction_type="receita",
            category="Rendimento",
            date=datetime.now()
        )
        self.assertTrue(result)
        self.assertEqual(len(self.manager.transactions), 1)
        self.assertEqual(self.manager.transactions[0].valor_com_sinal, 5000.0)

    def test_add_despesa_transaction(self):
        self.manager.add_transaction(
            description="Mercado",
            amount=350.0,
            transaction_type="despesa",
            category="Alimentação",
            date=datetime.now()
        )
        trans = self.manager.transactions[0]
        self.assertEqual(trans.valor_com_sinal, -350.0)
        self.assertEqual(trans.rotulo_tipo, "Débito (-)")

    def test_calculate_balance(self):
        self.manager.add_transaction("Salário", 5000, "receita", "Rendimento", datetime.now())
        self.manager.add_transaction("Aluguel", 1500, "despesa", "Moradia", datetime.now())
        res = self.manager.calculate_balance()
        self.assertEqual(res['receita_total'], 5000.0)
        self.assertEqual(res['despesa_total'], 1500.0)
        self.assertEqual(res['saldo'], 3500.0)

    def test_json_persistence(self):
        self.manager.add_transaction("Freelance", 1200, "receita", "Trabalho", "15-09-2026")
        self.manager.set_budget("Alimentação", 800)
        self.assertTrue(self.manager.save_to_file(self.json_file))

        loaded_manager = FinanceManager.load_from_file(self.json_file)
        self.assertEqual(len(loaded_manager.transactions), 1)
        self.assertEqual(loaded_manager.transactions[0].description, "Freelance")
        self.assertIn("Alimentação", loaded_manager.budgets)

    def test_export_import_excel_signs(self):
        # Cadastra uma receita (+) e uma despesa (-)
        self.manager.add_transaction("Venda", 800, "receita", "Vendas", "10-09-2026")
        self.manager.add_transaction("Conta de Luz", 200, "despesa", "Contas", "12-09-2026")
        
        # Exporta para Excel / CSV
        self.assertTrue(self.manager.export_to_excel(self.excel_file))
        self.assertTrue(os.path.exists(self.excel_file))

        # Importa em uma nova instância do FinanceManager
        new_manager = FinanceManager()
        self.assertTrue(new_manager.import_from_excel(self.excel_file))
        self.assertEqual(len(new_manager.transactions), 2)

        # Verifica se o sinal (-) foi detectado como despesa e (+) como receita
        despesas = [t for t in new_manager.transactions if t.transaction_type == "despesa"]
        receitas = [t for t in new_manager.transactions if t.transaction_type == "receita"]

        self.assertEqual(len(despesas), 1)
        self.assertEqual(len(receitas), 1)
        self.assertEqual(despesas[0].amount, 200.0)
        self.assertEqual(receitas[0].amount, 800.0)

class TestUtils(unittest.TestCase):
    def test_validate_amount(self):
        result, value = Utils.validate_amount("1000")
        self.assertTrue(result)
        self.assertEqual(value, 1000.0)

        result, msg = Utils.validate_amount("abc")
        self.assertFalse(result)

    def test_validate_date(self):
        result, date = Utils.validate_date("15-05-2026")
        self.assertTrue(result)
        self.assertIsInstance(date, datetime)

if __name__ == '__main__':
    unittest.main(verbosity=2)