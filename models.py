"""Aqilli Hisobchi Bot - Ma'lumot modellari"""

from dataclasses import dataclass
from datetime import datetime, date
from typing import Optional


@dataclass
class User:
    """Foydalanuvchi modeli"""
    id: int
    username: Optional[str]
    first_name: Optional[str]
    created_at: datetime


@dataclass
class Transaction:
    """Tranzaksiya modeli (kirim/chiqim)"""
    id: Optional[int]
    user_id: int
    type: str  # "income" yoki "expense"
    amount: float
    currency: str
    category: str
    description: Optional[str]
    date: datetime
    
    def is_income(self) -> bool:
        return self.type == "income"
    
    def is_expense(self) -> bool:
        return self.type == "expense"


@dataclass
class Debt:
    """Qarz modeli"""
    id: Optional[int]
    user_id: int
    type: str  # "given" (bergan) yoki "taken" (olgan)
    person_name: str
    phone: Optional[str]
    amount: float
    remaining: float
    currency: str
    description: Optional[str]
    due_date: Optional[date]
    is_paid: bool
    created_at: datetime
    
    def is_given(self) -> bool:
        """Biz bergan qarz"""
        return self.type == "given"
    
    def is_taken(self) -> bool:
        """Biz olgan qarz"""
        return self.type == "taken"
    
    def is_overdue(self) -> bool:
        """Muddat o'tganmi?"""
        if self.due_date and not self.is_paid:
            return date.today() > self.due_date
        return False


@dataclass
class DebtPayment:
    """Qarz to'lovi"""
    id: Optional[int]
    debt_id: int
    amount: float
    date: datetime
    note: Optional[str]
