import csv
import json
import os
import re
from datetime import datetime
from typing import List, Dict, Optional, Union
from colorama import Fore, Style

from models import Transacao, Orcamento, Meta

class FinanceManager:
    """
    Gerenciador principal do sistema de controle financeiro pessoal.
    """
    def __init__(self):
        self.transactions: List[Transacao] = []
        self.budgets: Dict[str, Orcamento] = {}
        self.goals: Dict[str, Meta] = {}

    def add_transaction(self, description: str, amount: float,
                        transaction_type: str, category: str,
                        date: Union[datetime, str]) -> bool:
        """
        Adiciona uma nova transação ao gerenciador com validação.
        """
        try:
            if isinstance(date, str):
                date = datetime.strptime(date.strip(), "%d-%m-%Y")

            trans = Transacao(
                description=description,
                amount=amount,
                transaction_type=transaction_type,
                category=category,
                date=date
            )
            self.transactions.append(trans)
            self.transactions.sort(key=lambda x: x.date)
            return True
        except (ValueError, KeyError) as e:
            print(Fore.RED + f"Erro ao adicionar transação: {e}")
            return False

    def view_transactions(self, transactions_to_show: Optional[List[Transacao]] = None):
        """Exibe transações em formato tabular legível."""
        target_list = transactions_to_show if transactions_to_show is not None else self.transactions
        
        if not target_list:
            print(f"{Fore.YELLOW}Nenhuma transação registrada.{Style.RESET_ALL}")
            return
        
        print(f"{'Índice':<7} | {'Data':<10} | {'Descrição':<25} | {'Valor (+/-)':<14} | {'Tipo':<12} | {'Categoria':<15}")
        print("-" * 90)
        
        for idx, t in enumerate(target_list):
            amount_color = Fore.GREEN if t.transaction_type == 'receita' else Fore.RED
            sign_str = f"+R$ {t.amount:,.2f}" if t.transaction_type == 'receita' else f"-R$ {t.amount:,.2f}"
            formatted_amount = f"{amount_color}{sign_str:<14}{Style.RESET_ALL}"
            
            date_str = t.date.strftime('%d/%m/%Y')
            desc = (t.description[:22] + '...') if len(t.description) > 25 else t.description
            
            print(f"{idx:<7} | {date_str:<10} | {desc:<25} | {formatted_amount} | "
                  f"{t.rotulo_tipo:<12} | {t.category:<15}")
        
        print(f"{Fore.CYAN}{'='*90}{Style.RESET_ALL}")

    def calculate_balance(self) -> Dict[str, Union[float, Dict]]:
        """Calcula o saldo atual, receitas e despesas totais."""
        total_income = sum(t.amount for t in self.transactions if t.transaction_type == "receita")
        total_expenses = sum(t.amount for t in self.transactions if t.transaction_type == "despesa")
        balance = total_income - total_expenses
        
        return {
            'receita_total': total_income,
            'despesa_total': total_expenses,
            'saldo': balance,
            'categorias_com_problema': self._check_budget_exceeded()
        }

    def _check_budget_exceeded(self) -> Dict[str, Dict[str, float]]:
        """Verifica se alguma categoria excedeu o limite do orçamento."""
        exceeded = {}
        for category, budget_obj in self.budgets.items():
            spent = sum(t.amount for t in self.transactions 
                        if t.category.lower() == category.lower() and t.transaction_type == 'despesa')
            if spent > budget_obj.amount:
                exceeded[category] = {
                    'gasto': spent,
                    'orçamento': budget_obj.amount,
                    'excedido': spent - budget_obj.amount
                }
        return exceeded

    def filter_transactions(self, category: Optional[str] = None,
                            start_date: Optional[datetime] = None,
                            end_date: Optional[datetime] = None,
                            transaction_type: Optional[str] = None) -> List[Transacao]:
        """Filtra transações com base em critérios."""
        filtered = self.transactions.copy()
        
        if category:
            filtered = [t for t in filtered if t.category.lower() == category.lower()]
            
        if start_date and end_date:
            filtered = [t for t in filtered if start_date <= t.date <= end_date]
            
        if transaction_type:
            filtered = [t for t in filtered if t.transaction_type == transaction_type.lower()]
            
        return filtered

    def view_transactions_by_category(self, category: str) -> None:
        """Exibe transações filtradas por categoria."""
        filtered = self.filter_transactions(category=category)
        if not filtered:
            print(Fore.YELLOW + f"Nenhuma transação na categoria '{category}'.")
            return
            
        total = sum(t.amount for t in filtered)
        print(Fore.CYAN + f"\nTRANSAÇÕES NA CATEGORIA '{category.upper()}':")
        print(f"Total na categoria: R$ {total:.2f}")
        self.view_transactions(filtered)

    def view_transactions_by_date_range(self, start_date: str, end_date: str) -> None:
        """Exibe transações em um intervalo de datas."""
        try:
            start = datetime.strptime(start_date, "%d-%m-%Y")
            end = datetime.strptime(end_date, "%d-%m-%Y")
            
            if start > end:
                print(Fore.RED + "Data inicial não pode ser maior que a data final!")
                return
                
            filtered = self.filter_transactions(start_date=start, end_date=end)
            if not filtered:
                print(Fore.YELLOW + f"Nenhuma transação entre {start_date} e {end_date}.")
                return
                
            total_income = sum(t.amount for t in filtered if t.transaction_type == 'receita')
            total_expenses = sum(t.amount for t in filtered if t.transaction_type == 'despesa')
            
            print(Fore.CYAN + f"\nTRANSAÇÕES DE {start_date} A {end_date}:")
            print(Fore.GREEN + f"Receita Total: R$ {total_income:.2f}")
            print(Fore.RED + f"Despesa Total: R$ {total_expenses:.2f}")
            print(Fore.BLUE + f"Saldo do Período: R$ {total_income - total_expenses:.2f}")
            
            self.view_transactions(filtered)
        except ValueError:
            print(Fore.RED + "Formato de data inválido. Use DD-MM-YYYY.")

    def monthly_report(self, year: int, month: int) -> Dict:
        """Gera relatório financeiro mensal."""
        filtered = [
            t for t in self.transactions 
            if t.date.year == year and t.date.month == month
        ]
        
        if not filtered:
            print(Fore.YELLOW + f"Nenhuma transação em {month:02d}/{year}.")
            return {}
            
        total_income = sum(t.amount for t in filtered if t.transaction_type == "receita")
        total_expenses = sum(t.amount for t in filtered if t.transaction_type == "despesa")
        balance = total_income - total_expenses

        print(Fore.CYAN + f"\nRELATÓRIO MENSAL - {month:02d}/{year}:")
        print(Fore.WHITE + "-" * 40)
        print(Fore.GREEN + f"Receita Total: R$ {total_income:.2f}")
        print(Fore.RED + f"Despesa Total: R$ {total_expenses:.2f}")
        print(Fore.BLUE + f"Saldo Mensal: R$ {balance:.2f}")
        print(Fore.WHITE + "-" * 40)
        
        categories = {t.category for t in filtered}
        print("\nDETALHAMENTO POR CATEGORIA:")
        for cat in sorted(categories):
            cat_income = sum(t.amount for t in filtered if t.category == cat and t.transaction_type == 'receita')
            cat_expenses = sum(t.amount for t in filtered if t.category == cat and t.transaction_type == 'despesa')
            
            print(f"\n{Fore.CYAN}{cat.upper()}{Style.RESET_ALL}")
            if cat_income > 0:
                print(f"  Receitas (+): {Fore.GREEN}R$ {cat_income:.2f}{Style.RESET_ALL}")
            if cat_expenses > 0:
                print(f"  Despesas (-): {Fore.RED}R$ {cat_expenses:.2f}{Style.RESET_ALL}")
                
            if cat in self.budgets:
                budget_val = self.budgets[cat].amount
                if cat_expenses > budget_val:
                    print(Fore.RED + f"  ⚠️ ORÇAMENTO EXCEDIDO em R$ {cat_expenses - budget_val:.2f}")
                else:
                    print(Fore.GREEN + f"  Orçamento restante: R$ {budget_val - cat_expenses:.2f}")

        return {
            'year': year,
            'month': month,
            'total_income': total_income,
            'total_expenses': total_expenses,
            'balance': balance
        }

    def edit_transaction(self, index: int,
                         description: Optional[str] = None,
                         amount: Optional[float] = None,
                         transaction_type: Optional[str] = None) -> bool:
        """Edita uma transação existente."""
        if index < 0 or index >= len(self.transactions):
            print(Fore.RED + "Índice de transação inválido.")
            return False

        t = self.transactions[index]
        new_desc = description.strip() if description and description.strip() else t.description
        new_amount = float(amount) if amount is not None and amount > 0 else t.amount
        new_type = transaction_type.lower().strip() if transaction_type and transaction_type.strip() else t.transaction_type

        try:
            updated_trans = Transacao(
                description=new_desc,
                amount=new_amount,
                transaction_type=new_type,
                category=t.category,
                date=t.date
            )
            self.transactions[index] = updated_trans
            self.transactions.sort(key=lambda x: x.date)
            return True
        except ValueError as e:
            print(Fore.RED + f"Erro ao editar transação: {e}")
            return False

    def remove_transaction(self, index: int) -> bool:
        """Remove uma transação pelo índice."""
        if index < 0 or index >= len(self.transactions):
            print(Fore.RED + "Índice de transação inválido.")
            return False
            
        self.transactions.pop(index)
        return True

    def export_to_excel(self, filename: str) -> bool:
        """
        Exporta transações para arquivo Excel / CSV no formato com sinal (+ / -).
        - Crédito (Receita): Valor positivo (+)
        - Débito (Despesa): Valor negativo (-)
        """
        try:
            if not filename.endswith('.csv') and not filename.endswith('.xlsx'):
                filename += '.csv'

            with open(filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f, delimiter=';')
                writer.writerow(["Data", "Descrição", "Categoria", "Tipo", "Valor_Sinal", "Valor_Absoluto"])
                
                for t in self.transactions:
                    valor_str = f"+{t.amount:.2f}" if t.transaction_type == "receita" else f"-{t.amount:.2f}"
                    tipo_str = "Crédito (+)" if t.transaction_type == "receita" else "Débito (-)"
                    writer.writerow([
                        t.date.strftime("%d-%m-%Y"),
                        t.description,
                        t.category,
                        tipo_str,
                        valor_str,
                        f"{t.amount:.2f}"
                    ])
            return True
        except Exception as e:
            print(Fore.RED + f"Erro ao exportar para Excel: {e}")
            return False

    def import_from_excel(self, filename: str) -> bool:
        """
        Importa transações de arquivo Excel / CSV com detecção automática de sinal:
        - Valores com sinal negativo (-) ou marcados como Débito/Despesa são importados como Despesa.
        - Valores com sinal positivo (+) ou marcados como Crédito/Receita são importados como Receita.
        """
        if not os.path.exists(filename):
            print(Fore.RED + f"Arquivo '{filename}' não encontrado.")
            return False

        try:
            imported_count = 0
            with open(filename, 'r', encoding='utf-8') as f:
                sample = f.read(2048)
                f.seek(0)
                delimiter = ';' if ';' in sample else (',' if ',' in sample else '\t')
                reader = csv.reader(f, delimiter=delimiter)
                header = [col.strip().lower() for col in next(reader, [])]

                for row in reader:
                    if not row or len(row) < 3:
                        continue

                    date_str = row[0].strip()
                    desc = row[1].strip()
                    category = row[2].strip() if len(row) > 2 else "Geral"
                    tipo_raw = row[3].strip().lower() if len(row) > 3 else ""
                    val_raw = row[4].strip() if len(row) > 4 else (row[3].strip() if len(row) > 3 else "0")

                    clean_val = re.sub(r'[^\d,.+-]', '', val_raw).replace(',', '.')
                    if not clean_val or clean_val == '-':
                        continue

                    numeric_val = float(clean_val)
                    
                    # Identifica palavras-chave inteiras sem confundir 'd' dentro de 'crédito'
                    tipo_words = set(re.findall(r'\w+', tipo_raw))
                    is_debito = (
                        numeric_val < 0 
                        or '-' in val_raw 
                        or bool(tipo_words & {'débito', 'debito', 'despesa', 'saida', 'saída'})
                    )

                    trans_type = "despesa" if is_debito else "receita"
                    abs_amount = abs(numeric_val)
                    if abs_amount == 0:
                        continue

                    try:
                        date_obj = datetime.strptime(date_str, "%d-%m-%Y")
                    except ValueError:
                        try:
                            date_obj = datetime.strptime(date_str, "%d/%m/%Y")
                        except ValueError:
                            date_obj = datetime.now()

                    self.add_transaction(
                        description=desc,
                        amount=abs_amount,
                        transaction_type=trans_type,
                        category=category,
                        date=date_obj
                    )
                    imported_count += 1

            print(Fore.GREEN + f"Sucesso! {imported_count} transações importadas de {filename}.")
            return True
        except Exception as e:
            print(Fore.RED + f"Erro ao importar arquivo Excel: {e}")
            return False

    def save_to_file(self, filename: str = "financas.json") -> bool:
        """Salva todos os dados no arquivo JSON."""
        try:
            data = {
                "version": "2.0",
                "transactions": [t.to_dict() for t in self.transactions],
                "budgets": [b.to_dict() for b in self.budgets.values()],
                "goals": [m.to_dict() for m in self.goals.values()]
            }
            with open(filename, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            return True
        except Exception as e:
            print(Fore.RED + f"Erro ao salvar arquivo JSON: {e}")
            return False

    @classmethod
    def load_from_file(cls, filename: str = "financas.json") -> "FinanceManager":
        """Carrega dados a partir do arquivo JSON (ou migra arquivo legado .dat se existir)."""
        manager = cls()

        if not os.path.exists(filename):
            legado_dat = "financas.dat"
            if os.path.exists(legado_dat):
                print(Fore.YELLOW + "Detectado arquivo de dados legado (.dat). Migrando para JSON...")
                try:
                    import pickle
                    with open(legado_dat, 'rb') as f:
                        data = pickle.load(f)
                        raw_trans = data.get('transactions', [])
                        for t in raw_trans:
                            if isinstance(t, dict):
                                manager.add_transaction(
                                    description=t.get('description', 'Migrado'),
                                    amount=t.get('amount', 0),
                                    transaction_type=t.get('type', 'despesa'),
                                    category=t.get('category', 'Geral'),
                                    date=t.get('date', datetime.now())
                                )
                    manager.save_to_file(filename)
                    print(Fore.GREEN + "Migração para JSON concluída com sucesso!")
                except Exception as e:
                    print(Fore.RED + f"Falha na migração do legado: {e}")
            return manager

        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)

            for t_data in data.get("transactions", []):
                manager.transactions.append(Transacao.from_dict(t_data))

            for b_data in data.get("budgets", []):
                b_obj = Orcamento.from_dict(b_data)
                manager.budgets[b_obj.category] = b_obj

            for m_data in data.get("goals", []):
                m_obj = Meta.from_dict(m_data)
                manager.goals[m_obj.name] = m_obj

            manager.transactions.sort(key=lambda x: x.date)
            return manager
        except Exception as e:
            print(Fore.RED + f"Erro ao carregar dados do JSON: {e}")
            return manager

    def set_budget(self, category: str, amount: float) -> bool:
        """Define orçamento limite para uma categoria."""
        if amount <= 0:
            print(Fore.RED + "O valor do orçamento deve ser positivo.")
            return False
            
        self.budgets[category] = Orcamento(category=category, amount=amount)
        return True

    def view_budgets(self) -> None:
        """Exibe todos os orçamentos e limites."""
        if not self.budgets:
            print(Fore.YELLOW + "Nenhum orçamento definido.")
            return
            
        print(f"{'Categoria':<20} | {'Orçamento':<12} | {'Gasto':<12} | {'Saldo Restante':<15} | {'Status':<10}")
        print("-" * 75)
        
        for cat, b_obj in sorted(self.budgets.items()):
            spent = sum(t.amount for t in self.transactions 
                        if t.category.lower() == cat.lower() and t.transaction_type == 'despesa')
            rem = b_obj.amount - spent
            status = Fore.GREEN + "Dentro" if spent <= b_obj.amount else Fore.RED + "Excedido"
            
            print(f"{cat:<20} | R$ {b_obj.amount:<9.2f} | R$ {spent:<9.2f} | R$ {rem:<12.2f} | {status}{Style.RESET_ALL}")

    def set_financial_goal(self, goal_name: str, target_amount: float, target_date_str: str) -> bool:
        """Cadastra uma nova meta financeira."""
        try:
            target_date = datetime.strptime(target_date_str.strip(), "%d-%m-%Y")
            meta = Meta(name=goal_name, target_amount=target_amount, target_date=target_date)
            self.goals[meta.name] = meta
            return True
        except ValueError:
            print(Fore.RED + "Formato de data inválido. Use DD-MM-YYYY.")
            return False

    def add_to_goal(self, goal_name: str, amount: float) -> bool:
        """Adiciona saldo guardado a uma meta financeira."""
        if goal_name not in self.goals:
            print(Fore.RED + f"Meta '{goal_name}' não encontrada.")
            return False
            
        if amount <= 0:
            print(Fore.RED + "O valor deve ser positivo.")
            return False
            
        self.goals[goal_name].saved_amount += float(amount)
        return True

    def view_goals(self) -> None:
        """Exibe progresso das metas financeiras."""
        if not self.goals:
            print(Fore.YELLOW + "Nenhuma meta definida.")
            return
            
        for name, goal in self.goals.items():
            progress = (goal.saved_amount / goal.target_amount) * 100 if goal.target_amount > 0 else 0
            rem = goal.target_amount - goal.saved_amount
            days_rem = (goal.target_date - datetime.now()).days
            
            print(Fore.CYAN + f"\nMeta: {name}")
            print(f"Progresso: [{'#' * int(progress//5)}{' ' * (20 - int(progress//5))}] {progress:.1f}%")
            print(f"Arrecadado: R$ {goal.saved_amount:.2f} de R$ {goal.target_amount:.2f}")
            print(f"Restante: R$ {rem:.2f}")
            print(f"Prazo: {goal.target_date.strftime('%d/%m/%Y')} ({days_rem} dias restantes)")