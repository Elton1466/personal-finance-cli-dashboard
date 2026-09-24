# 🐍 Controle Financeiro Pessoal em Python (`controle-financeiro-python`)

Este repositório contém uma aplicação modular desenvolvida em **Python 3.10+** para gestão financeira pessoal via terminal (CLI). O sistema permite o gerenciamento completo de receitas e despesas, controle de orçamentos por categoria, cadastro de metas financeiras com barra de progresso, persistência segura em **JSON** e suporte para **importação e exportação em formato Excel / CSV com convenção de sinal (+ / -)**.

---

## 🎨 Convencionalismo de Sinal (+ / -) & Excel

O sistema utiliza a convenção clara de Engenharia Financeira:
- **Crédito / Receita (+)**: Valores positivos indicando entradas no saldo.
- **Débito / Despesa (-)**: Valores negativos indicando saídas do saldo.

### Exportação para Excel / CSV
Exporta relatórios estruturados com a sinalização visual do fluxo de caixa:
```csv
Data;Descrição;Categoria;Tipo;Valor_Sinal;Valor_Absoluto
15-09-2026;Salário Mensal;Rendimento;Crédito (+);+5000.00;5000.00
16-09-2026;Pagamento Aluguel;Moradia;Débito (-);-1500.00;1500.00
```

### Importação Inteligente de Planilhas
O importador reconhece automaticamente:
- Valores numéricos negativos (ex: `-150.00` ou `-R$ 150,00`) ou marcados como "Débito / Despesa" são importados como **Despesas**.
- Valores numéricos positivos (ex: `+2500.00` ou `2500.00`) ou marcados como "Crédito / Receita" são importados como **Receitas**.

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
    ├── main.py                    # Loop principal CLI e gerenciador de menus
    ├── finance_manager.py         # Regras de negócio, relatórios, JSON e Excel
    ├── models.py                  # Dataclasses (Transacao, Orcamento, Meta)
    └── utils.py                   # Validações defensivas (Datas, CPF, Moedas)
└── tests/
    └── test_finance.py            # Testes unitários com unittest
```

### Destaques de Engenharia de Software
- **Modelagem com `@dataclass` (`models.py`)**: Substituição de dicionários genéricos por modelos fortemente tipados com validação no `__post_init__`.
- **Persistência Segura em JSON (`financas.json`)**: Eliminação de dependência do `pickle` binário por um formato de armazenamento seguro, portátil e legível por humanos, incluindo migração automática do formato legado.
- **Validação Defensiva de Dados (`utils.py`)**: Sanitização de entradas do usuário para datas, valores numéricos e formatação de tabelas ANSI.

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

### 2. Executar a Aplicação CLI
```bash
make run
```
ou:
```bash
python3 src/main.py
```

---

## 🤖 Nota de Transparência e Uso de IA

> [!NOTE]
> A refatoração da base de código em Dataclasses, migração da persistência de `pickle` para JSON, implementação da importação/exportação Excel com regras de sinal (+ / -), suíte de testes unitários e a elaboração desta documentação contaram com o auxílio de **Inteligência Artificial (Google Antigravity AI Agent)** como ferramenta de assistência no processo de engenharia de software.

---

## 👤 Autoria
Desenvolvido por **Elton Araújo** no âmbito do Bacharelado em Sistemas de Informação.
