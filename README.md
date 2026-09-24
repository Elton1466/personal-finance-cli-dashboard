# 🐍 Controle Financeiro Pessoal em Python (`controle-financeiro-python`)

Este repositório contém uma aplicação modular desenvolvida em **Python 3.10+** para gestão financeira pessoal via terminal (CLI) com um **Dashboard Interativo de Saúde Financeira** (Rich Terminal + Web HTML5 Chart.js), controle de orçamentos por categoria, cadastro de metas financeiras com barra de progresso, persistência segura em **JSON** e suporte para **importação e exportação em formato Excel / CSV com convenção de sinal (+ / -)**.

---

## 📊 Dashboard de Saúde Financeira (Gráficos e Filtros)

O projeto inclui um **Dashboard completo** com duplo modo de visualização:

1. **Dashboard Interativo no Terminal (Rich CLI)**:
   - **Diagnóstico Automático de Saúde Financeira**: Classificação em níveis (🔴 Crítico, 🟡 Atenção, 🟢 Bom, 🌟 Excelente) baseado no comprometimento de renda (%) e saldo líquido.
   - **Métricas de KPI**: Receita Total (Créditos +), Despesa Total (Débitos -), Saldo Líquido e Taxa de Poupança (%).
   - **Gráficos de Barras em ASCII**: Visualização proporcional de gastos por categoria.
   - **Barras de Progresso de Orçamentos**: Indicadores visuais de consumo dos limites por categoria.
   - **Filtros Interativos**: Filtragem em tempo real por Categoria e Intervalo de Datas.

2. **Dashboard Web Interativo (HTML5 + Chart.js)**:
   - Gera um arquivo `dashboard.html` visual e interativo contendo:
     - **Gráfico de Rosca (Donut Chart)** para distribuição de despesas por categoria.
     - **Gráfico de Barras Duplo** para evolução mensal de Receitas vs Despesas.
     - Cards de métricas com suporte a modo escuro (*Dark Mode*).

---

## 🎨 Convencionalismo de Sinal (+ / -) & Excel

- **Crédito / Receita (+)**: Valores positivos indicando entradas no saldo.
- **Débito / Despesa (-)**: Valores negativos indicando saídas do saldo.

### Exportação para Excel / CSV
Exporta relatórios estruturados com a sinalização visual do fluxo de caixa:
```csv
Data;Descrição;Categoria;Tipo;Valor_Sinal;Valor_Absoluto
15-09-2026;Salário Mensal;Rendimento;Crédito (+);+5000.00;5000.00
16-09-2026;Pagamento Aluguel;Moradia;Débito (-);-1500.00;1500.00
```

---

## 🏗️ Arquitetura e Estrutura do Código

```
controle-financeiro-python/
├── .gitignore
├── Makefile                       # Automação de execução e suíte de testes
├── README.md                      # Documentação técnica e acadêmica
├── data/                          # Diretório de dados de exemplo
│   └── transactions.csv
├── src/
│   ├── main.py                    # Loop principal CLI e gerenciador de menus
│   ├── dashboard.py               # Dashboard Interativo (Rich CLI + Web Chart.js)
│   ├── finance_manager.py         # Regras de negócio, relatórios, JSON e Excel
│   ├── models.py                  # Dataclasses (Transacao, Orcamento, Meta)
│   └── utils.py                   # Validações defensivas (Datas, CPF, Moedas)
└── tests/
    ├── test_dashboard.py          # Testes unitários do Dashboard e KPIs
    └── test_finance.py            # Testes unitários das regras de negócio
```

---

## ⚙️ Como Executar e Testar

### Pré-requisitos
- Python 3.10 ou superior.

### 1. Executar os Testes Unitários
```bash
make test
```
ou via `unittest` direto:
```bash
python3 -m unittest discover -s tests
```

### 2. Executar a Aplicação CLI e Abrir o Dashboard
```bash
make run
```
No menu principal, selecione a opção `4. 📊 Dashboard de Saúde Financeira (Gráficos & Filtros)`.

---

## 🤖 Nota de Transparência e Uso de IA

> [!NOTE]
> A arquitetura em Dataclasses, implementação do Dashboard com Rich e Chart.js, persistência JSON, exportação/importação Excel (+ / -), suíte de testes unitários e a elaboração desta documentação contaram com o auxílio de **Inteligência Artificial (Google Antigravity AI Agent)** como ferramenta de assistência no processo de engenharia de software.

---

## 👤 Autoria
Desenvolvido por **Elton Araújo** no âmbito do Bacharelado em Sistemas de Informação.
