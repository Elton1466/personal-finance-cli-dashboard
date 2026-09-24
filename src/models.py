from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any, Union

@dataclass
class Transacao:
    """
    Representa uma transação financeira individual (Receita/Crédito ou Despesa/Débito).
    """
    description: str
    amount: float
    transaction_type: str  # 'receita' ou 'despesa'
    category: str
    date: datetime

    def __post_init__(self):
        self.description = self.description.strip()
        self.category = self.category.strip()
        self.transaction_type = self.transaction_type.lower().strip()
        if self.transaction_type not in ["receita", "despesa"]:
            raise ValueError("Tipo de transação deve ser 'receita' (crédito) ou 'despesa' (débito).")
        self.amount = abs(float(self.amount))

    @property
    def valor_com_sinal(self) -> float:
        """
        Retorna o valor positivo (+) para Receita/Crédito e negativo (-) para Despesa/Débito.
        """
        return self.amount if self.transaction_type == "receita" else -self.amount

    @property
    def rotulo_tipo(self) -> str:
        """
        Retorna o rótulo amigável (Crédito (+) ou Débito (-)).
        """
        return "Crédito (+)" if self.transaction_type == "receita" else "Débito (-)"

    def to_dict(self) -> Dict[str, Any]:
        """Converte a transação para dicionário serializável em JSON."""
        return {
            "description": self.description,
            "amount": self.amount,
            "type": self.transaction_type,
            "category": self.category,
            "date": self.date.strftime("%d-%m-%Y")
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Transacao":
        """Cria uma instância de Transacao a partir de dicionário."""
        data_obj = data["date"]
        if isinstance(data_obj, str):
            data_obj = datetime.strptime(data_obj, "%d-%m-%Y")

        return cls(
            description=data["description"],
            amount=float(data["amount"]),
            transaction_type=data["type"],
            category=data["category"],
            date=data_obj
        )

@dataclass
class Orcamento:
    """
    Representa o limite de orçamento cadastrado para uma categoria.
    """
    category: str
    amount: float

    def __post_init__(self):
        self.category = self.category.strip()
        self.amount = float(self.amount)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "category": self.category,
            "amount": self.amount
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Orcamento":
        return cls(
            category=data["category"],
            amount=float(data["amount"])
        )

@dataclass
class Meta:
    """
    Representa uma meta financeira de poupança.
    """
    name: str
    target_amount: float
    target_date: datetime
    saved_amount: float = 0.0
    created_at: datetime = field(default_factory=datetime.now)

    def __post_init__(self):
        self.name = self.name.strip()
        self.target_amount = float(self.target_amount)
        self.saved_amount = float(self.saved_amount)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "name": self.name,
            "target_amount": self.target_amount,
            "target_date": self.target_date.strftime("%d-%m-%Y"),
            "saved_amount": self.saved_amount,
            "created_at": self.created_at.strftime("%d-%m-%Y %H:%M:%S")
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Meta":
        target_date = data["target_date"]
        if isinstance(target_date, str):
            target_date = datetime.strptime(target_date, "%d-%m-%Y")
        
        created_at = data.get("created_at")
        if isinstance(created_at, str):
            try:
                created_at = datetime.strptime(created_at, "%d-%m-%Y %H:%M:%S")
            except ValueError:
                created_at = datetime.now()
        elif not isinstance(created_at, datetime):
            created_at = datetime.now()

        return cls(
            name=data["name"],
            target_amount=float(data["target_amount"]),
            target_date=target_date,
            saved_amount=float(data.get("saved_amount", 0.0)),
            created_at=created_at
        )
