from typing import List

from fastapi import Depends, FastAPI, Response, status
from sqlalchemy.orm import Session

from . import crud, models, schemas
from .database import Base, engine, get_db

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Library Management System API")


# -------------------- BOOKS --------------------
@app.post("/books", response_model=schemas.BookOut, status_code=status.HTTP_201_CREATED)
def create_book(book: schemas.BookCreate, db: Session = Depends(get_db)):
    return crud.create_book(db, book)


@app.get("/books", response_model=List[schemas.BookOut])
def read_books(db: Session = Depends(get_db)):
    return crud.get_books(db)


@app.get("/books/available", response_model=List[schemas.BookOut])
def read_available_books(db: Session = Depends(get_db)):
    return crud.get_available_books(db)


@app.get("/books/{book_id}", response_model=schemas.BookOut)
def read_book(book_id: int, db: Session = Depends(get_db)):
    return crud.get_book(db, book_id)


@app.put("/books/{book_id}", response_model=schemas.BookOut)
def update_book(book_id: int, payload: schemas.BookUpdate, db: Session = Depends(get_db)):
    return crud.update_book(db, book_id, payload)


@app.delete("/books/{book_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_book(book_id: int, db: Session = Depends(get_db)):
    crud.delete_book(db, book_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# -------------------- MEMBERS --------------------
@app.post("/members", response_model=schemas.MemberOut, status_code=status.HTTP_201_CREATED)
def create_member(member: schemas.MemberCreate, db: Session = Depends(get_db)):
    return crud.create_member(db, member)


@app.get("/members", response_model=List[schemas.MemberOut])
def read_members(db: Session = Depends(get_db)):
    return crud.get_members(db)


@app.get("/members/{member_id}", response_model=schemas.MemberOut)
def read_member(member_id: int, db: Session = Depends(get_db)):
    return crud.get_member(db, member_id)


@app.put("/members/{member_id}", response_model=schemas.MemberOut)
def update_member(member_id: int, payload: schemas.MemberUpdate, db: Session = Depends(get_db)):
    return crud.update_member(db, member_id, payload)


@app.delete("/members/{member_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_member(member_id: int, db: Session = Depends(get_db)):
    crud.delete_member(db, member_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@app.get("/members/{member_id}/borrowed", response_model=List[schemas.TransactionOut])
def read_member_borrowed(member_id: int, db: Session = Depends(get_db)):
    return crud.get_member_borrowed_books(db, member_id)


# -------------------- TRANSACTIONS --------------------
@app.post("/transactions/borrow", response_model=schemas.TransactionOut, status_code=status.HTTP_201_CREATED)
def borrow_book(payload: schemas.TransactionCreate, db: Session = Depends(get_db)):
    return crud.create_transaction(db, payload)


@app.post("/transactions/{transaction_id}/return", response_model=schemas.TransactionOut)
def return_book(transaction_id: int, db: Session = Depends(get_db)):
    return crud.return_book(db, transaction_id)


@app.get("/transactions/overdue", response_model=List[schemas.TransactionOut])
def read_overdue_transactions(db: Session = Depends(get_db)):
    return crud.get_overdue_transactions(db)


# -------------------- FINES --------------------
@app.post("/fines/{fine_id}/pay", response_model=schemas.FineOut)
def pay_fine(fine_id: int, db: Session = Depends(get_db)):
    return crud.pay_fine(db, fine_id)
