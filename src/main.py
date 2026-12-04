import argparse
import os
import sys
from datetime import datetime
from pathlib import Path
from colorama import Fore, Style, init

# Garante inclusão do diretório src no PYTHONPATH
sys.path.insert(0, str(Path(__file__).parent))

from finance_manager import FinanceManager
from utils import Utils
from dashboard import FinancialDashboard, menu_dashboard

init(autoreset=True)

DATA_FILE = os.getenv("FINANCE_DATA_FILE", "financas.json")
DATE_FORMAT = "%d-%m-%Y"

class FinancialApp:
    def __init__(self):
        self.manager = FinanceManager.load_from_file(DATA_FILE)
        self.running = True

    def run(self):
        """Loop principal da aplicação CLI."""
        while self.running:
            try:
                self.show_main_menu()
                choice = input("\nEscolha uma opção: ").strip()
                self.handle_choice(choice)
            except KeyboardInterrupt:
                self.exit_app()
            except Exception as e:
                print_error(f"Erro inesperado: {str(e)}")
                if not Utils.confirm_action("Deseja continuar executando?"):
                    self.exit_app()

    def show_main_menu(self):
        """Exibe o menu principal formatado."""
        clear_screen()
        print_header("CONTROLE FINANCEIRO PESSOAL (PYTHON)")

        menu_options = [
            ("1", "Adicionar transação (Receita/Crédito + ou Despesa/Débito -)"),
            ("2", "Visualizar todas as transações"),
            ("3", "Calcular saldo geral"),
            ("4", "📊 Dashboard de Saúde Financeira (Gráficos & Filtros)"),
            ("5", "Filtrar por categoria"),
            ("6", "Filtrar por intervalo de datas"),
            ("7", "Gerar relatório mensal"),
            ("8", "Editar transação"),
            ("9", "Remover transação"),
            ("10", "Exportar para Excel / CSV (Crédito + / Débito -)"),
            ("11", "Importar de Excel / CSV (Reconhece sinal +/-)"),
            ("12", "Definir orçamento por categoria"),
            ("13", "Visualizar orçamentos"),
            ("14", "Cadastrar meta financeira"),
            ("15", "Visualizar progresso das metas"),
            ("0", "Salvar e Sair")
        ]

        for key, option in menu_options:
            if key == "0":
                color = Fore.RED
            elif key == "4":
                color = Fore.YELLOW + Style.BRIGHT
            elif key in ["10", "11"]:
                color = Fore.CYAN
            else:
                color = Fore.WHITE
            print(f"{color}{key:>2}. {option}")

    def handle_choice(self, choice: str):
        """Processa a opção selecionada pelo usuário."""
        actions = {
            '1': self.add_transaction,
            '2': self.view_transactions,
            '3': self.show_balance,
            '4': self.open_dashboard,
            '5': self.filter_by_category,
            '6': self.filter_by_date,
            '7': self.generate_monthly_report,
            '8': self.edit_transaction,
            '9': self.remove_transaction,
            '10': self.export_to_excel,
            '11': self.import_from_excel,
            '12': self.set_budget,
            '13': self.view_budgets,
            '14': self.set_goal,
            '15': self.view_goals,
            '0': self.exit_app
        }

        action = actions.get(choice)
        if action:
            action()
        else:
            print_error("Opção inválida. Tente novamente.")
            input("\nPressione Enter para continuar...")

    def open_dashboard(self):
        """Abre o Dashboard Interativo de Saúde Financeira."""
        menu_dashboard(self.manager)

    def add_transaction(self):
        """Adiciona uma nova transação com opção de Crédito ou Débito."""
        clear_screen()
        print_header("ADICIONAR TRANSAÇÃO")

        date = Utils.input_with_validation(
            "Data (DD-MM-YYYY) [Enter para Hoje]: ",
            lambda d: (True, datetime.now().strftime("%d-%m-%Y")) if not d.strip() else Utils.validate_date(d, DATE_FORMAT)
        )
        if isinstance(date, datetime):
            date_str = date.strftime("%d-%m-%Y")
        else:
            date_str = date

        description = input("Descrição da transação: ").strip()
        while not description:
            print_error("A descrição não pode ser vazia!")
            description = input("Descrição da transação: ").strip()

        amount = Utils.input_with_validation(
            "Valor monetário: R$ ",
            Utils.validate_amount,
            allow_negative=False
        )

        transaction_type = Utils.input_with_validation(
            "Tipo ([1] Receita/Crédito + | [2] Despesa/Débito -): ",
            lambda x: (True, "receita") if x.strip() in ["1", "receita", "credito", "crédito", "+"] else
                      ((True, "despesa") if x.strip() in ["2", "despesa", "debito", "débito", "-"] else
                      (False, "Tipo inválido! Escolha 1 para Receita/Crédito ou 2 para Despesa/Débito."))
        )

        category = input("Categoria (ex: Alimentação, Salário, Moradia): ").strip()
        while not category:
            print_error("A categoria não pode ser vazia!")
            category = input("Categoria: ").strip()

        if self.manager.add_transaction(description, amount, transaction_type, category, date_str):
            if self.save_data():
                print_success(f"Transação de {transaction_type.upper()} adicionada com sucesso!")
        input("\nPressione Enter para continuar...")

    def view_transactions(self):
        """Exibe todas as transações cadastradas."""
        clear_screen()
        print_header("VISUALIZAR TODAS AS TRANSAÇÕES")
        self.manager.view_transactions()
        input("\nPressione Enter para continuar...")

    def show_balance(self):
        """Exibe o resumo do saldo financeiro."""
        clear_screen()
        print_header("SALDO E RESUMO FINANCEIRO")
        res = self.manager.calculate_balance()

        print(f"Receita Total (Créditos +): {Fore.GREEN}R$ {res['receita_total']:,.2f}{Style.RESET_ALL}")
        print(f"Despesa Total (Débitos -) : {Fore.RED}R$ {res['despesa_total']:,.2f}{Style.RESET_ALL}")

        balance_color = Fore.GREEN if res['saldo'] >= 0 else Fore.RED
        print(f"\nSALDO LÍQUIDO ATUAL        : {balance_color}R$ {res['saldo']:,.2f}{Style.RESET_ALL}\n")

        if res['categorias_com_problema']:
            print_error("⚠️ Categorias com Orçamento Excedido:")
            for cat, data in res['categorias_com_problema'].items():
                print(f"  • {cat.upper()}: Gasto R$ {data['gasto']:.2f} (Limite: R$ {data['orçamento']:.2f} | Excedido em R$ {data['excedido']:.2f})")

        input("\nPressione Enter para continuar...")

    def filter_by_category(self):
        """Filtra transações por categoria."""
        clear_screen()
        print_header("FILTRAR POR CATEGORIA")

        if not self.manager.transactions:
            print_error("Nenhuma transação cadastrada.")
            input("\nPressione Enter para continuar...")
            return

        categories = sorted({t.category for t in self.manager.transactions})
        print("\nCategorias disponíveis:")
        for i, cat in enumerate(categories, 1):
            print(f" {i}. {cat}")

        cat_input = input("\nDigite o nome da categoria ou número: ").strip()
        try:
            if cat_input.isdigit():
                category = categories[int(cat_input) - 1]
            else:
                category = cat_input
            self.manager.view_transactions_by_category(category)
        except (ValueError, IndexError):
            print_error("Seleção de categoria inválida!")

        input("\nPressione Enter para continuar...")

    def filter_by_date(self):
        """Filtra transações por intervalo de datas."""
        clear_screen()
        print_header("FILTRAR POR INTERVALO DE DATAS")

        start_date = Utils.input_with_validation(
            "Data inicial (DD-MM-YYYY): ",
            Utils.validate_date,
            date_format=DATE_FORMAT
        )
        end_date = Utils.input_with_validation(
            "Data final (DD-MM-YYYY): ",
            Utils.validate_date,
            date_format=DATE_FORMAT
        )

        start_str = start_date.strftime(DATE_FORMAT) if isinstance(start_date, datetime) else start_date
        end_str = end_date.strftime(DATE_FORMAT) if isinstance(end_date, datetime) else end_date

        self.manager.view_transactions_by_date_range(start_str, end_str)
        input("\nPressione Enter para continuar...")

    def generate_monthly_report(self):
        """Gera relatório mensal detalhado."""
        clear_screen()
        print_header("RELATÓRIO MENSAL")

        year = Utils.input_with_validation(
            "Ano (YYYY): ",
            lambda x: (True, int(x)) if x.isdigit() and len(x) == 4 else (False, "Ano inválido! Use o formato YYYY.")
        )
        month = Utils.input_with_validation(
            "Mês (MM): ",
            lambda x: (True, int(x)) if x.isdigit() and 1 <= int(x) <= 12 else (False, "Mês inválido! Use de 01 a 12.")
        )

        self.manager.monthly_report(year, month)
        input("\nPressione Enter para continuar...")

    def edit_transaction(self):
        """Edita uma transação pelo índice."""
        clear_screen()
        print_header("EDITAR TRANSAÇÃO")

        if not self.manager.transactions:
            print_error("Nenhuma transação cadastrada.")
            input("\nPressione Enter para continuar...")
            return

        self.manager.view_transactions()
        try:
            index = int(input("\nDigite o índice da transação a editar: "))
            if index < 0 or index >= len(self.manager.transactions):
                print_error("Índice inválido!")
                input("\nPressione Enter para continuar...")
                return

            t = self.manager.transactions[index]
            print("\n(Deixe em branco para manter o valor atual)")
            new_desc = input(f"Nova descrição [{t.description}]: ").strip()
            new_desc = new_desc if new_desc else None

            new_amount_str = input(f"Novo valor [{t.amount}]: ").strip()
            new_amount = float(new_amount_str) if new_amount_str else None

            new_type = input(f"Novo tipo (receita/despesa) [{t.transaction_type}]: ").strip().lower()
            new_type = new_type if new_type in ["receita", "despesa"] else None

            if self.manager.edit_transaction(index, new_desc, new_amount, new_type):
                if self.save_data():
                    print_success("Transação editada com sucesso!")
        except ValueError:
            print_error("Índice deve ser um número inteiro!")

        input("\nPressione Enter para continuar...")

    def remove_transaction(self):
        """Remove uma transação pelo índice."""
        clear_screen()
        print_header("REMOVER TRANSAÇÃO")

        if not self.manager.transactions:
            print_error("Nenhuma transação cadastrada.")
            input("\nPressione Enter para continuar...")
            return

        self.manager.view_transactions()
        try:
            index = int(input("\nDigite o índice da transação a remover: "))
            if Utils.confirm_action("Tem certeza que deseja remover esta transação?"):
                if self.manager.remove_transaction(index):
                    if self.save_data():
                        print_success("Transação removida com sucesso!")
        except ValueError:
            print_error("Índice deve ser um número inteiro!")

        input("\nPressione Enter para continuar...")

    def export_to_excel(self):
        """Exporta transações para arquivo Excel / CSV formatado com sinal (+ / -)."""
        clear_screen()
        print_header("EXPORTAR PARA EXCEL / CSV")

        default_file = f"transacoes_{datetime.now().strftime('%Y%m%d')}.csv"
        filename = input(f"Nome do arquivo de saída [{default_file}]: ").strip()
        filename = filename if filename else default_file

        if self.manager.export_to_excel(filename):
            print_success(f"Transações exportadas com sucesso para '{filename}'!")
            print(Fore.CYAN + "Nota: Débitos/Despesas gravados como (-) e Créditos/Receitas como (+).")
        input("\nPressione Enter para continuar...")

    def import_from_excel(self):
        """Importa transações de Excel / CSV com detecção automática de sinal (+ / -)."""
        clear_screen()
        print_header("IMPORTAR DE EXCEL / CSV")

        filename = input("Digite o caminho/nome do arquivo Excel/CSV para importar: ").strip()
        if self.manager.import_from_excel(filename):
            self.save_data()
        input("\nPressione Enter para continuar...")

    def set_budget(self):
        """Define orçamento para uma categoria."""
        clear_screen()
        print_header("DEFINIR ORÇAMENTO MENSAL")

        category = input("Categoria: ").strip()
        while not category:
            print_error("A categoria não pode ser vazia!")
            category = input("Categoria: ").strip()

        amount = Utils.input_with_validation(
            "Valor do orçamento limite: R$ ",
            Utils.validate_amount,
            allow_negative=False
        )

        if self.manager.set_budget(category, amount) and self.save_data():
            print_success(f"Orçamento para '{category.upper()}' definido em R$ {amount:.2f}!")
        input("\nPressione Enter para continuar...")

    def view_budgets(self):
        """Exibe orçamentos e limites por categoria."""
        clear_screen()
        print_header("ORÇAMENTOS POR CATEGORIA")
        self.manager.view_budgets()
        input("\nPressione Enter para continuar...")

    def set_goal(self):
        """Cadastra uma meta financeira."""
        clear_screen()
        print_header("CADASTRAR META FINANCEIRA")

        name = input("Nome da meta (ex: Viagem de Férias, Reserva de Emergência): ").strip()
        while not name:
            print_error("O nome da meta não pode ser vazio!")
            name = input("Nome da meta: ").strip()

        amount = Utils.input_with_validation(
            "Valor alvo: R$ ",
            Utils.validate_amount,
            allow_negative=False
        )
        target_date = Utils.input_with_validation(
            "Data alvo (DD-MM-YYYY): ",
            Utils.validate_date,
            date_format=DATE_FORMAT,
            allow_future=True
        )
        target_date_str = target_date.strftime(DATE_FORMAT) if isinstance(target_date, datetime) else target_date

        if self.manager.set_financial_goal(name, amount, target_date_str) and self.save_data():
            print_success(f"Meta '{name}' cadastrada com sucesso!")
        input("\nPressione Enter para continuar...")

    def view_goals(self):
        """Exibe o progresso das metas financeiras."""
        clear_screen()
        print_header("METAS FINANCEIRAS E PROGRESSO")
        self.manager.view_goals()
        input("\nPressione Enter para continuar...")

    def save_data(self) -> bool:
        """Salva as alterações no arquivo JSON."""
        return self.manager.save_to_file(DATA_FILE)

    def exit_app(self):
        """Encerra a aplicação com salvamento automático."""
        if Utils.confirm_action("\nTem certeza que deseja encerrar o programa?"):
            if self.save_data():
                print(Fore.GREEN + "\n✓ Dados salvos com sucesso em 'financas.json'. Até logo!")
            else:
                print(Fore.RED + "\n⚠️ Atenção: Ocorreu um erro ao salvar os dados!")
            self.running = False

def clear_screen():
    os.system('cls' if os.name == 'nt' else 'clear')

def print_header(title):
    print(Fore.CYAN + "\n" + "=" * 70)
    print(Fore.CYAN + f"{title.center(70)}")
    print(Fore.CYAN + "=" * 70 + Style.RESET_ALL)

def print_success(msg):
    print(Fore.GREEN + f"\n✓ {msg}" + Style.RESET_ALL)

def print_error(msg):
    print(Fore.RED + f"\n✗ {msg}" + Style.RESET_ALL)

def parse_args(argv=None):
    parser = argparse.ArgumentParser(
        description="Personal Finance CLI & Financial Health Dashboard"
    )
    parser.add_argument(
        "--import-csv",
        dest="import_csv",
        help="Import transactions from a signed CSV/Excel file in headless mode.",
    )
    parser.add_argument(
        "--export-html",
        dest="export_html",
        help="Generate a standalone Chart.js HTML5 dashboard to the given path.",
    )
    parser.add_argument(
        "--summary",
        action="store_true",
        help="Print KPI summary metrics to stdout and exit.",
    )
    return parser.parse_args(argv)


def run_headless(args) -> int:
    manager = FinanceManager() if args.import_csv else FinanceManager.load_from_file(DATA_FILE)
    if args.import_csv and not manager.import_from_excel(args.import_csv):
        return 1

    dashboard = FinancialDashboard(manager)
    if args.export_html:
        generated = dashboard.gerar_dashboard_web(args.export_html)
        print_success(f"HTML dashboard generated at: {generated}")

    if args.summary:
        kpis = dashboard.calcular_kpis(manager.transactions)
        status_title, _, _ = dashboard.determinar_status_saude(
            kpis["comprometimento"], kpis["saldo"]
        )
        print(
            f"Transactions: {len(manager.transactions)} | "
            f"Income: {kpis['receitas']:.2f} | "
            f"Expenses: {kpis['despesas']:.2f} | "
            f"Net Balance: {kpis['saldo']:.2f} | "
            f"Savings Rate: {kpis['taxa_poupanca']:.1f}% | "
            f"Status: {status_title}"
        )
    return 0


if __name__ == "__main__":
    try:
        cli_args = parse_args()
        if cli_args.import_csv or cli_args.export_html or cli_args.summary:
            sys.exit(run_headless(cli_args))
        app = FinancialApp()
        app.run()
    except Exception as e:
        print_error(f"Erro fatal na aplicação: {str(e)}")
        sys.exit(1)
