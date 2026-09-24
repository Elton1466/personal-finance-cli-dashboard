import os
import sys
import json
import webbrowser
from datetime import datetime
from typing import List, Dict, Optional, Tuple
from pathlib import Path

from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.text import Text
from rich.prompt import Prompt

from models import Transacao
from finance_manager import FinanceManager

console = Console()

class FinancialDashboard:
    """
    Dashboard interativo para acompanhamento de Saúde Financeira.
    Oferece relatórios visuais no terminal (Rich) e exportação em HTML Interativo (Chart.js).
    """
    def __init__(self, manager: FinanceManager):
        self.manager = manager

    def calcular_kpis(self, transacoes: List[Transacao]) -> Dict[str, float]:
        """Calcula os indicadores-chave de desempenho (KPIs) de saúde financeira."""
        receitas = sum(t.amount for t in transacoes if t.transaction_type == "receita")
        despesas = sum(t.amount for t in transacoes if t.transaction_type == "despesa")
        saldo = receitas - despesas
        taxa_poupanca = ((receitas - despesas) / receitas * 100) if receitas > 0 else 0.0
        comprometimento = (despesas / receitas * 100) if receitas > 0 else (100.0 if despesas > 0 else 0.0)

        return {
            "receitas": receitas,
            "despesas": despesas,
            "saldo": saldo,
            "taxa_poupanca": taxa_poupanca,
            "comprometimento": comprometimento
        }

    def determinar_status_saude(self, comprometimento: float, saldo: float) -> Tuple[str, str, str]:
        """
        Retorna o diagnóstico de Saúde Financeira: (Nível, Cor, Descrição).
        """
        if saldo < 0 or comprometimento > 90:
            return "🔴 CRÍTICO", "bold red", "Seus gastos ultrapassaram o limite seguro. Risco de endividamento!"
        elif comprometimento >= 70:
            return "🟡 ATENÇÃO", "bold yellow", "Gastos elevados em relação à receita. Reduza despesas não essenciais."
        elif comprometimento >= 50:
            return "🟢 BOM", "bold green", "Saúde financeira estável. Boa margem de segurança."
        else:
            return "🌟 EXCELENTE", "bold bright_green", "Excelente controle financeiro! Alta capacidade de investimento."

    def exibir_dashboard_terminal(self, category_filter: Optional[str] = None,
                                  start_date: Optional[datetime] = None,
                                  end_date: Optional[datetime] = None):
        """Renderiza o Dashboard no terminal usando a biblioteca Rich."""
        console.clear()
        
        # Aplicar Filtros
        transacoes_filtradas = self.manager.filter_transactions(
            category=category_filter,
            start_date=start_date,
            end_date=end_date
        )

        kpis = self.calcular_kpis(transacoes_filtradas)
        status_titulo, status_cor, status_desc = self.determinar_status_saude(
            kpis["comprometimento"], kpis["saldo"]
        )

        # Cabeçalho Principal
        console.print(Panel(
            Text("📊 DASHBOARD DE SAÚDE FINANCEIRA", justify="center", style="bold cyan"),
            subtitle="Análise Visual & Indicadores Chave"
        ))

        # 1. Painel de Diagnóstico de Saúde
        info_saude = (
            f"[bold]Status:[/] [{status_cor}]{status_titulo}[/]\n"
            f"[bold]Diagnóstico:[/] {status_desc}\n"
            f"[bold]Comprometimento da Renda:[/] {kpis['comprometimento']:.1f}%\n"
            f"[bold]Taxa de Poupança:[/] {kpis['taxa_poupanca']:.1f}%"
        )
        console.print(Panel(info_saude, title="🏥 Diagnóstico de Saúde Financeira", border_style=status_cor))

        # 2. Tabela de Métricas Principais (KPIs)
        table_kpis = Table(title="💰 Resumo Financeiro (KPIs)", expand=True)
        table_kpis.add_column("Métrica", style="cyan", justify="left")
        table_kpis.add_column("Valor Formatado", justify="right")
        table_kpis.add_column("Sinal", justify="center")

        table_kpis.add_row("Receita Total (Créditos)", f"R$ {kpis['receitas']:,.2f}", "[green]+[/green]")
        table_kpis.add_row("Despesa Total (Débitos)", f"R$ {kpis['despesas']:,.2f}", "[red]-[/red]")
        saldo_style = "green" if kpis['saldo'] >= 0 else "red"
        table_kpis.add_row("Saldo Líquido", f"R$ {kpis['saldo']:,.2f}", f"[{saldo_style}]{'+' if kpis['saldo']>=0 else '-'}[/{saldo_style}]")

        console.print(table_kpis)

        # 3. Gráfico de Barras em ASCII - Despesas por Categoria
        despesas_por_cat: Dict[str, float] = {}
        for t in transacoes_filtradas:
            if t.transaction_type == "despesa":
                despesas_por_cat[t.category] = despesas_por_cat.get(t.category, 0.0) + t.amount

        if despesas_por_cat:
            console.print("\n[bold cyan]📈 Distribuição de Despesas por Categoria:[/bold cyan]")
            max_despesa = max(despesas_por_cat.values())
            largura_max_barra = 30

            table_grafico = Table(show_header=True, header_style="bold yellow", expand=True)
            table_grafico.add_column("Categoria", style="white", width=20)
            table_grafico.add_column("Gráfico de Proporção", width=35)
            table_grafico.add_column("Valor", justify="right", width=15)
            table_grafico.add_column("% Total", justify="right", width=10)

            total_desp = kpis["despesas"] if kpis["despesas"] > 0 else 1.0
            for cat, val in sorted(despesas_por_cat.items(), key=lambda x: x[1], reverse=True):
                proporcao = int((val / max_despesa) * largura_max_barra)
                barra = "█" * proporcao
                pct = (val / total_desp) * 100
                table_grafico.add_row(cat, f"[red]{barra}[/red]", f"R$ {val:,.2f}", f"{pct:.1f}%")

            console.print(table_grafico)
        else:
            console.print("[yellow]Nenhuma despesa registrada para o período/filtro selecionado.[/yellow]")

        # 4. Status de Orçamentos por Categoria
        if self.manager.budgets:
            console.print("\n[bold cyan]🎯 Status dos Orçamentos Limite:[/bold cyan]")
            table_budgets = Table(expand=True)
            table_budgets.add_column("Categoria", style="white")
            table_budgets.add_column("Limite", justify="right")
            table_budgets.add_column("Gasto Atual", justify="right")
            table_budgets.add_column("Progresso de Consumo", width=25)
            table_budgets.add_column("Status", justify="center")

            for cat, b_obj in sorted(self.manager.budgets.items()):
                gasto = sum(t.amount for t in transacoes_filtradas if t.category.lower() == cat.lower() and t.transaction_type == 'despesa')
                pct_consumo = min(100.0, (gasto / b_obj.amount * 100.0)) if b_obj.amount > 0 else 100.0
                bar_len = int(pct_consumo / 5)
                bar_str = "█" * bar_len + "░" * (20 - bar_len)

                if gasto > b_obj.amount:
                    status_b = "[red]EXCEDIDO[/red]"
                    bar_color = "red"
                else:
                    status_b = "[green]OK[/green]"
                    bar_color = "green"

                table_budgets.add_row(
                    cat,
                    f"R$ {b_obj.amount:,.2f}",
                    f"R$ {gasto:,.2f}",
                    f"[{bar_color}]{bar_str}[/{bar_color}] {pct_consumo:.0f}%",
                    status_b
                )

            console.print(table_budgets)

    def gerar_dashboard_web(self, filename: str = "dashboard.html") -> str:
        """
        Gera um Dashboard Web interativo em HTML5 + Chart.js com gráficos e estatísticas.
        """
        kpis = self.calcular_kpis(self.manager.transactions)
        
        # Agrupa despesas por categoria
        despesas_por_cat: Dict[str, float] = {}
        for t in self.manager.transactions:
            if t.transaction_type == "despesa":
                despesas_por_cat[t.category] = despesas_por_cat.get(t.category, 0.0) + t.amount

        cat_labels = list(despesas_por_cat.keys())
        cat_values = list(despesas_por_cat.values())

        # Agrupa evolução por mês (YYYY-MM)
        evolucao_mensal: Dict[str, Dict[str, float]] = {}
        for t in self.manager.transactions:
            mes_chave = t.date.strftime("%Y-%m")
            if mes_chave not in evolucao_mensal:
                evolucao_mensal[mes_chave] = {"receita": 0.0, "despesa": 0.0}
            evolucao_mensal[mes_chave][t.transaction_type] += t.amount

        meses = sorted(evolucao_mensal.keys())
        receitas_mes = [evolucao_mensal[m]["receita"] for m in meses]
        despesas_mes = [evolucao_mensal[m]["despesa"] for m in meses]

        html_content = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>📊 Dashboard de Saúde Financeira</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        :root {{
            --bg-color: #0f172a;
            --card-bg: #1e293b;
            --text-color: #f8fafc;
            --accent-green: #22c55e;
            --accent-red: #ef4444;
            --accent-blue: #3b82f6;
        }}
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background-color: var(--bg-color);
            color: var(--text-color);
            margin: 0;
            padding: 20px;
        }}
        .header {{
            text-align: center;
            padding: 20px;
            margin-bottom: 20px;
        }}
        .kpi-container {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}
        .kpi-card {{
            background: var(--card-bg);
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(0,0,0,0.3);
            text-align: center;
        }}
        .kpi-title {{ font-size: 0.9rem; color: #94a3b8; text-transform: uppercase; }}
        .kpi-value {{ font-size: 1.8rem; font-weight: bold; margin: 10px 0; }}
        .charts-container {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(450px, 1fr));
            gap: 25px;
        }}
        .chart-card {{
            background: var(--card-bg);
            padding: 20px;
            border-radius: 12px;
            box-shadow: 0 4px 6px -1px rgba(0,0,0,0.3);
        }}
        .chart-card h3 {{ text-align: center; color: #cbd5e1; margin-bottom: 15px; }}
    </style>
</head>
<body>
    <div class="header">
        <h1>📊 Dashboard de Saúde Financeira</h1>
        <p>Visão Consolidada de Fluxo de Caixa e Categorias</p>
    </div>

    <div class="kpi-container">
        <div class="kpi-card">
            <div class="kpi-title">Receita Total (+)</div>
            <div class="kpi-value" style="color: var(--accent-green);">R$ {kpis['receitas']:,.2f}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-title">Despesa Total (-)</div>
            <div class="kpi-value" style="color: var(--accent-red);">R$ {kpis['despesas']:,.2f}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-title">Saldo Líquido</div>
            <div class="kpi-value" style="color: {'var(--accent-green)' if kpis['saldo']>=0 else 'var(--accent-red)'};">R$ {kpis['saldo']:,.2f}</div>
        </div>
        <div class="kpi-card">
            <div class="kpi-title">Taxa de Poupança</div>
            <div class="kpi-value" style="color: var(--accent-blue);">{kpis['taxa_poupanca']:.1f}%</div>
        </div>
    </div>

    <div class="charts-container">
        <div class="chart-card">
            <h3>🍩 Despesas por Categoria</h3>
            <canvas id="chartCategorias"></canvas>
        </div>
        <div class="chart-card">
            <h3>📈 Evolução Mensal (Receita vs Despesa)</h3>
            <canvas id="chartEvolucao"></canvas>
        </div>
    </div>

    <script>
        // Gráfico de Categoria (Donut Chart)
        const ctxCat = document.getElementById('chartCategorias').getContext('2d');
        new Chart(ctxCat, {{
            type: 'doughnut',
            data: {{
                labels: {json.dumps(cat_labels, ensure_ascii=False)},
                datasets: [{{
                    data: {json.dumps(cat_values)},
                    backgroundColor: ['#ef4444', '#f59e0b', '#10b981', '#3b82f6', '#8b5cf6', '#ec4899', '#64748b']
                }}]
            }},
            options: {{ responsive: true, plugins: {{ legend: {{ position: 'bottom', labels: {{ color: '#f8fafc' }} }} }} }}
        }});

        // Gráfico de Evolução Mensal (Bar Chart)
        const ctxEv = document.getElementById('chartEvolucao').getContext('2d');
        new Chart(ctxEv, {{
            type: 'bar',
            data: {{
                labels: {json.dumps(meses)},
                datasets: [
                    {{ label: 'Receita (+)', data: {json.dumps(receitas_mes)}, backgroundColor: '#22c55e' }},
                    {{ label: 'Despesa (-)', data: {json.dumps(despesas_mes)}, backgroundColor: '#ef4444' }}
                ]
            }},
            options: {{
                responsive: true,
                scales: {{
                    x: {{ ticks: {{ color: '#f8fafc' }} }},
                    y: {{ ticks: {{ color: '#f8fafc' }} }}
                }},
                plugins: {{ legend: {{ labels: {{ color: '#f8fafc' }} }} }}
            }}
        }});
    </script>
</body>
</html>
"""
        with open(filename, 'w', encoding='utf-8') as f:
            f.write(html_content)

        return filename

def menu_dashboard(manager: FinanceManager):
    """Submenu interativo para o Dashboard."""
    dash = FinancialDashboard(manager)

    while True:
        console.clear()
        console.print(Panel(
            Text("📊 MENU DO DASHBOARD FINANCEIRO", justify="center", style="bold cyan"),
            subtitle="Escolha o modo de visualização ou filtro"
        ))

        console.print(" [1] Exibir Dashboard Interativo no Terminal (Rich CLI)")
        console.print(" [2] Filtrar Dashboard por Categoria")
        console.print(" [3] Filtrar Dashboard por Intervalo de Datas")
        console.print(" [4] Gerar Dashboard Web (HTML5 Interativo com Gráficos Chart.js)")
        console.print(" [0] Voltar ao Menu Principal\n")

        opcao = Prompt.ask("Escolha uma opção", choices=["1", "2", "3", "4", "0"], default="1")

        if opcao == "1":
            dash.exibir_dashboard_terminal()
            Prompt.ask("\nPressione Enter para continuar")
        elif opcao == "2":
            cat = Prompt.ask("Digite o nome da Categoria para filtrar")
            dash.exibir_dashboard_terminal(category_filter=cat)
            Prompt.ask("\nPressione Enter para continuar")
        elif opcao == "3":
            dt_ini_str = Prompt.ask("Data Inicial (DD-MM-YYYY)")
            dt_fim_str = Prompt.ask("Data Final (DD-MM-YYYY)")
            try:
                dt_ini = datetime.strptime(dt_ini_str, "%d-%m-%Y")
                dt_fim = datetime.strptime(dt_fim_str, "%d-%m-%Y")
                dash.exibir_dashboard_terminal(start_date=dt_ini, end_date=dt_fim)
            except ValueError:
                console.print("[red]Formato de data inválido! Use DD-MM-YYYY.[/red]")
            Prompt.ask("\nPressione Enter para continuar")
        elif opcao == "4":
            arq = dash.gerar_dashboard_web()
            console.print(f"[green]✓ Dashboard Web gerado com sucesso em '{arq}'![/green]")
            abs_path = str(Path(arq).resolve())
            console.print(f"[cyan]Abrindo no seu navegador: file://{abs_path}[/cyan]")
            try:
                webbrowser.open(f"file://{abs_path}")
            except Exception:
                pass
            Prompt.ask("\nPressione Enter para continuar")
        elif opcao == "0":
            break
