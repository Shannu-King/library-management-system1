from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import and_
from sqlalchemy.orm import Session

from . import config, models, schemas


def _validate_book_copy_consistency(total_copies: int, available_copies: int) -> None:
    if available_copies > total_copies:
        raise HTTPException(status_code=400, detail="available_copies cannot exceed total_copies")


def _overdue_active_count(db: Session, member_id: int, now: datetime) -> int:
    return (
        db.query(models.Transaction)
        .filter(
            models.Transaction.member_id == member_id,
            models.Transaction.returned_at.is_(None),
            models.Transaction.due_date < now,
        )
        .count()
    )


def update_member_suspension_status(db: Session, member_id: int) -> models.Member:
    member = db.query(models.Member).filter(models.Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")

    now = datetime.utcnow()
    overdue_count = _overdue_active_count(db, member_id, now)

    if overdue_count >= config.SUSPENSION_OVERDUE_THRESHOLD:
        member.status = models.MemberStatus.SUSPENDED
    else:
        member.status = models.MemberStatus.ACTIVE
    return member


# -------------------- BOOKS --------------------
def create_book(db: Session, book: schemas.BookCreate):
    _validate_book_copy_consistency(book.total_copies, book.available_copies)
    db_book = models.Book(**book.model_dump())
    db.add(db_book)
    db.commit()
    db.refresh(db_book)
    return db_book


def get_books(db: Session):
    return db.query(models.Book).all()


def get_book(db: Session, book_id: int):
    book = db.query(models.Book).filter(models.Book.id == book_id).first()
    if not book:
        raise HTTPException(status_code=404, detail="Book not found")
    return book


def update_book(db: Session, book_id: int, payload: schemas.BookUpdate):
    book = get_book(db, book_id)
    update_data = payload.model_dump(exclude_unset=True)

    total_copies = update_data.get("total_copies", book.total_copies)
    available_copies = update_data.get("available_copies", book.available_copies)
    _validate_book_copy_consistency(total_copies, available_copies)

    for key, value in update_data.items():
        setattr(book, key, value)

    db.commit()
    db.refresh(book)
    return book


def delete_book(db: Session, book_id: int):
    book = get_book(db, book_id)
    any_txn_exists = (
        db.query(models.Transaction)
        .filter(models.Transaction.book_id == book_id)
        .first()
    )
    if any_txn_exists:
        raise HTTPException(status_code=400, detail="Cannot delete a book with transaction history")

    db.delete(book)
    db.commit()


def get_available_books(db: Session):
    return (
        db.query(models.Book)
        .filter(
            models.Book.status == models.BookStatus.AVAILABLE,
            models.Book.available_copies > 0,
        )
        .all()
    )


# -------------------- MEMBERS --------------------
def create_member(db: Session, member: schemas.MemberCreate):
    db_member = models.Member(**member.model_dump())
    db.add(db_member)
    db.commit()
    db.refresh(db_member)
    return db_member


def get_members(db: Session):
    return db.query(models.Member).all()


def get_member(db: Session, member_id: int):
    member = db.query(models.Member).filter(models.Member.id == member_id).first()
    if not member:
        raise HTTPException(status_code=404, detail="Member not found")
    return member


def update_member(db: Session, member_id: int, payload: schemas.MemberUpdate):
    member = get_member(db, member_id)
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(member, key, value)
    db.commit()
    db.refresh(member)
    return member


def delete_member(db: Session, member_id: int):
    member = get_member(db, member_id)
    any_txn_exists = (
        db.query(models.Transaction)
        .filter(models.Transaction.member_id == member_id)
        .first()
    )
    if any_txn_exists:
        raise HTTPException(status_code=400, detail="Cannot delete a member with transaction history")

    unpaid_fines = (
        db.query(models.Fine)
        .filter(models.Fine.member_id == member_id, models.Fine.paid_at.is_(None))
        .first()
    )
    if unpaid_fines:
        raise HTTPException(status_code=400, detail="Cannot delete a member with unpaid fines")

    db.delete(member)
    db.commit()


def get_member_borrowed_books(db: Session, member_id: int):
    get_member(db, member_id)
    now = datetime.utcnow()
    txns = (
        db.query(models.Transaction)
        .filter(
            models.Transaction.member_id == member_id,
            models.Transaction.returned_at.is_(None),
        )
        .all()
    )

    changed = False
    for txn in txns:
        if txn.due_date < now and txn.status == models.TransactionStatus.ACTIVE:
            txn.status = models.TransactionStatus.OVERDUE
            changed = True
    if changed:
        db.commit()

    return txns


# -------------------- TRANSACTIONS --------------------
def create_transaction(db: Session, transaction: schemas.TransactionCreate):
    try:
        member = get_member(db, transaction.member_id)
        book = get_book(db, transaction.book_id)
        now = datetime.utcnow()

        update_member_suspension_status(db, member.id)

        if member.status == models.MemberStatus.SUSPENDED:
            raise HTTPException(status_code=400, detail="Member is suspended")

        unpaid_fines = (
            db.query(models.Fine)
            .filter(models.Fine.member_id == member.id, models.Fine.paid_at.is_(None))
            .first()
        )
        if unpaid_fines:
            raise HTTPException(status_code=400, detail="Member has unpaid fines")

        active_loans = (
            db.query(models.Transaction)
            .filter(models.Transaction.member_id == member.id, models.Transaction.returned_at.is_(None))
            .count()
        )
        if active_loans >= config.MAX_BORROW_LIMIT:
            raise HTTPException(
                status_code=400,
                detail=f"Borrowing limit reached (max {config.MAX_BORROW_LIMIT} books)",
            )

        if book.status != models.BookStatus.AVAILABLE:
            raise HTTPException(status_code=400, detail=f"Book is {book.status.value} and not borrowable")

        if book.available_copies < 1:
            raise HTTPException(status_code=400, detail="Book is currently unavailable")

        due_date = now + timedelta(days=config.LOAN_PERIOD_DAYS)
        db_txn = models.Transaction(
            book_id=book.id,
            member_id=member.id,
            borrowed_at=now,
            due_date=due_date,
            status=models.TransactionStatus.ACTIVE,
        )

        book.available_copies -= 1
        if book.available_copies == 0:
            book.status = models.BookStatus.BORROWED

        db.add(db_txn)
        db.commit()
        db.refresh(db_txn)
        return db_txn
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Borrow transaction failed: {exc}")


def return_book(db: Session, transaction_id: int):
    try:
        txn = db.query(models.Transaction).filter(models.Transaction.id == transaction_id).first()
        if not txn:
            raise HTTPException(status_code=404, detail="Transaction not found")
        if txn.returned_at is not None:
            raise HTTPException(status_code=400, detail="Book already returned")

        now = datetime.utcnow()
        txn.returned_at = now

        overdue_days = max((now - txn.due_date).days, 0)
        if overdue_days > 0:
            txn.status = models.TransactionStatus.OVERDUE
            fine_amount = overdue_days * config.OVERDUE_FINE_PER_DAY
            fine = models.Fine(
                member_id=txn.member_id,
                transaction_id=txn.id,
                amount=fine_amount,
            )
            db.add(fine)
        else:
            txn.status = models.TransactionStatus.RETURNED

        book = get_book(db, txn.book_id)
        book.available_copies += 1
        if book.status == models.BookStatus.BORROWED and book.available_copies > 0:
            book.status = models.BookStatus.AVAILABLE

        update_member_suspension_status(db, txn.member_id)

        db.commit()
        db.refresh(txn)
        return txn
    except HTTPException:
        db.rollback()
        raise
    except Exception as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Return transaction failed: {exc}")


def get_overdue_transactions(db: Session):
    now = datetime.utcnow()
    txns = (
        db.query(models.Transaction)
        .filter(
            models.Transaction.returned_at.is_(None),
            models.Transaction.due_date < now,
            models.Transaction.status.in_([models.TransactionStatus.ACTIVE, models.TransactionStatus.OVERDUE]),
        )
        .all()
    )

    changed_members = set()
    changed_txn = False
    for txn in txns:
        if txn.status != models.TransactionStatus.OVERDUE:
            txn.status = models.TransactionStatus.OVERDUE
            changed_txn = True
        changed_members.add(txn.member_id)

    for member_id in changed_members:
        update_member_suspension_status(db, member_id)
        changed_txn = True

    if changed_txn:
        db.commit()

    return txns


def pay_fine(db: Session, fine_id: int):
    fine = db.query(models.Fine).filter(models.Fine.id == fine_id).first()
    if not fine:
        raise HTTPException(status_code=404, detail="Fine not found")
    if fine.paid_at is not None:
        raise HTTPException(status_code=400, detail="Fine already paid")

    fine.paid_at = datetime.utcnow()
    update_member_suspension_status(db, fine.member_id)
    db.commit()
    db.refresh(fine)
    return fine
