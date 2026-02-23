from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from .models import BookStatus, MemberStatus, TransactionStatus


class BookBase(BaseModel):
    isbn: str = Field(min_length=10, max_length=32)
    title: str
    author: str
    category: str
    status: BookStatus = BookStatus.AVAILABLE
    total_copies: int = Field(ge=1)
    available_copies: int = Field(ge=0)


class BookCreate(BookBase):
    pass


class BookUpdate(BaseModel):
    isbn: Optional[str] = Field(default=None, min_length=10, max_length=32)
    title: Optional[str] = None
    author: Optional[str] = None
    category: Optional[str] = None
    status: Optional[BookStatus] = None
    total_copies: Optional[int] = Field(default=None, ge=1)
    available_copies: Optional[int] = Field(default=None, ge=0)


class BookOut(BookBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


class MemberBase(BaseModel):
    name: str
    email: EmailStr
    membership_number: str
    status: MemberStatus = MemberStatus.ACTIVE


class MemberCreate(MemberBase):
    pass


class MemberUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[EmailStr] = None
    membership_number: Optional[str] = None
    status: Optional[MemberStatus] = None


class MemberOut(MemberBase):
    id: int
    model_config = ConfigDict(from_attributes=True)


class TransactionCreate(BaseModel):
    book_id: int
    member_id: int


class TransactionOut(BaseModel):
    id: int
    book_id: int
    member_id: int
    borrowed_at: datetime
    due_date: datetime
    returned_at: Optional[datetime]
    status: TransactionStatus
    model_config = ConfigDict(from_attributes=True)


class FineOut(BaseModel):
    id: int
    member_id: int
    transaction_id: int
    amount: float
    paid_at: Optional[datetime]
    model_config = ConfigDict(from_attributes=True)
