# Library Management System API (FastAPI)

A complete RESTful API implementation for books, members, borrowing transactions, overdue tracking, fines, and member suspension rules.

## Features Covered

- Full Books CRUD
  - `POST /books`
  - `GET /books`
  - `GET /books/{id}`
  - `PUT /books/{id}`
  - `DELETE /books/{id}`
  - `GET /books/available`
- Full Members CRUD
  - `POST /members`
  - `GET /members`
  - `GET /members/{id}`
  - `PUT /members/{id}`
  - `DELETE /members/{id}`
  - `GET /members/{id}/borrowed`
- Transaction lifecycle
  - `POST /transactions/borrow`
  - `POST /transactions/{id}/return`
  - `GET /transactions/overdue`
- Fine management
  - `POST /fines/{id}/pay`

## Business Rules Implemented

- Max 3 concurrent borrowed books per member (configurable).
- Loan period is 14 days (configurable).
- Overdue fine is `$0.50/day` (configurable).
- Members with unpaid fines cannot borrow.
- Members with `>=3` concurrently overdue active books are automatically suspended.
- Book state transitions are enforced (`available`, `borrowed`, `reserved`, `maintenance`).

## Tech Stack

- FastAPI
- SQLAlchemy
- Pydantic
- SQLite (default, via `DATABASE_URL` env var)
- Pytest + FastAPI TestClient

## Project Structure

```
library-management-system-api/
  app/
    config.py
    crud.py
    database.py
    main.py
    models.py
    schemas.py
  tests/
    conftest.py
    test_api.py
  requirements.txt
  .env.example
  README.md
```

## Setup

1. Create virtual environment and activate it.
2. Install dependencies:

```bash
pip install -r requirements.txt
```

3. (Optional) Configure environment variables from `.env.example`.

4. Run API:

```bash
uvicorn app.main:app --reload
```

5. Open docs:
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

## Run Tests

```bash
pytest -q
```

## Notes

- All timestamps are UTC-based (`datetime.utcnow()`).
- Borrow and return operations use explicit `commit/rollback` error handling to keep multi-step changes atomic.
- Business constants are centralized in `app/config.py` (environment-variable driven).
