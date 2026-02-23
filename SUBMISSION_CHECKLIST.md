# Submission Checklist (Library Management System API)

## Core Endpoints

- [x] POST /books
- [x] GET /books
- [x] GET /books/{id}
- [x] PUT /books/{id}
- [x] DELETE /books/{id}
- [x] GET /books/available

- [x] POST /members
- [x] GET /members
- [x] GET /members/{id}
- [x] PUT /members/{id}
- [x] DELETE /members/{id}
- [x] GET /members/{id}/borrowed

- [x] POST /transactions/borrow
- [x] POST /transactions/{id}/return
- [x] GET /transactions/overdue

- [x] POST /fines/{id}/pay

## Business Rules

- [x] Max concurrent borrow limit enforced (configurable)
- [x] 14-day loan period enforced (configurable)
- [x] Overdue fine ($0.50/day) applied (configurable)
- [x] Member blocked when unpaid fine exists
- [x] Member auto-suspended with >= 3 concurrent overdue books (configurable)

## Data Integrity and State Machine

- [x] Book status transitions enforced during borrow/return
- [x] Borrow blocked for non-borrowable status and no available copies
- [x] Borrow and return use commit/rollback guarded multi-step DB updates

## Quality and Reproducibility

- [x] Project setup and run instructions: README.md
- [x] Env configuration template: .env.example
- [x] Automated tests for CRUD + business flows: tests/test_api.py
- [x] Current verification: pytest passed (5 tests)
- [x] Endpoint smoke verification: 21/21 success responses
