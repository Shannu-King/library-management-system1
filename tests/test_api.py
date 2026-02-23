from datetime import datetime, timedelta

from app import models


def _create_book(client, isbn_suffix="1"):
    payload = {
        "isbn": f"97812345678{isbn_suffix}",
        "title": f"Book {isbn_suffix}",
        "author": "Author",
        "category": "General",
        "status": "available",
        "total_copies": 2,
        "available_copies": 2,
    }
    return client.post("/books", json=payload)


def _create_member(client, suffix="1"):
    payload = {
        "name": f"Member {suffix}",
        "email": f"member{suffix}@example.com",
        "membership_number": f"M-{suffix}",
        "status": "active",
    }
    return client.post("/members", json=payload)


def test_book_crud_and_available_endpoint(client):
    create_res = _create_book(client, "1")
    assert create_res.status_code == 201
    book_id = create_res.json()["id"]

    list_res = client.get("/books")
    assert list_res.status_code == 200
    assert len(list_res.json()) == 1

    get_res = client.get(f"/books/{book_id}")
    assert get_res.status_code == 200

    update_res = client.put(
        f"/books/{book_id}",
        json={"title": "Updated Title", "status": "maintenance", "available_copies": 1, "total_copies": 2},
    )
    assert update_res.status_code == 200
    assert update_res.json()["title"] == "Updated Title"
    assert update_res.json()["status"] == "maintenance"

    available_res = client.get("/books/available")
    assert available_res.status_code == 200
    assert available_res.json() == []

    delete_res = client.delete(f"/books/{book_id}")
    assert delete_res.status_code == 204


def test_member_crud_and_borrowed_endpoint(client):
    book_res = _create_book(client, "2")
    member_res = _create_member(client, "2")
    book_id = book_res.json()["id"]
    member_id = member_res.json()["id"]

    list_members = client.get("/members")
    assert list_members.status_code == 200
    assert len(list_members.json()) == 1

    get_member = client.get(f"/members/{member_id}")
    assert get_member.status_code == 200

    borrow = client.post("/transactions/borrow", json={"book_id": book_id, "member_id": member_id})
    assert borrow.status_code == 201

    borrowed = client.get(f"/members/{member_id}/borrowed")
    assert borrowed.status_code == 200
    assert len(borrowed.json()) == 1

    update_member = client.put(f"/members/{member_id}", json={"name": "Renamed Member"})
    assert update_member.status_code == 200
    assert update_member.json()["name"] == "Renamed Member"


def test_return_creates_fine_when_overdue(client, db_session):
    book_res = _create_book(client, "3")
    member_res = _create_member(client, "3")

    borrow = client.post(
        "/transactions/borrow",
        json={"book_id": book_res.json()["id"], "member_id": member_res.json()["id"]},
    )
    assert borrow.status_code == 201
    transaction_id = borrow.json()["id"]

    txn = db_session.query(models.Transaction).filter(models.Transaction.id == transaction_id).first()
    txn.due_date = datetime.utcnow() - timedelta(days=3)
    db_session.commit()

    ret = client.post(f"/transactions/{transaction_id}/return")
    assert ret.status_code == 200
    assert ret.json()["status"] == "overdue"

    fine = db_session.query(models.Fine).filter(models.Fine.transaction_id == transaction_id).first()
    assert fine is not None
    assert fine.amount >= 1.5


def test_member_gets_suspended_with_three_concurrent_overdues(client, db_session):
    member_res = _create_member(client, "4")
    member_id = member_res.json()["id"]

    transaction_ids = []
    for idx in range(4, 7):
        book_res = _create_book(client, str(idx))
        borrow = client.post("/transactions/borrow", json={"book_id": book_res.json()["id"], "member_id": member_id})
        assert borrow.status_code == 201
        transaction_ids.append(borrow.json()["id"])

    for txn_id in transaction_ids:
        txn = db_session.query(models.Transaction).filter(models.Transaction.id == txn_id).first()
        txn.due_date = datetime.utcnow() - timedelta(days=1)
    db_session.commit()

    overdue_res = client.get("/transactions/overdue")
    assert overdue_res.status_code == 200
    assert len(overdue_res.json()) == 3

    member = db_session.query(models.Member).filter(models.Member.id == member_id).first()
    assert member.status == models.MemberStatus.SUSPENDED

    extra_book = _create_book(client, "9")
    blocked = client.post("/transactions/borrow", json={"book_id": extra_book.json()["id"], "member_id": member_id})
    assert blocked.status_code == 400
    assert "suspended" in blocked.json()["detail"].lower()


def test_unpaid_fine_blocks_borrow_and_pay_fine_unblocks(client, db_session):
    book_res = _create_book(client, "10")
    member_res = _create_member(client, "10")
    member_id = member_res.json()["id"]

    borrow = client.post("/transactions/borrow", json={"book_id": book_res.json()["id"], "member_id": member_id})
    txn_id = borrow.json()["id"]

    txn = db_session.query(models.Transaction).filter(models.Transaction.id == txn_id).first()
    txn.due_date = datetime.utcnow() - timedelta(days=2)
    db_session.commit()

    ret = client.post(f"/transactions/{txn_id}/return")
    assert ret.status_code == 200

    fine = db_session.query(models.Fine).filter(models.Fine.transaction_id == txn_id).first()
    assert fine is not None

    another_book = _create_book(client, "11")
    blocked = client.post("/transactions/borrow", json={"book_id": another_book.json()["id"], "member_id": member_id})
    assert blocked.status_code == 400
    assert "unpaid fines" in blocked.json()["detail"].lower()

    pay = client.post(f"/fines/{fine.id}/pay")
    assert pay.status_code == 200

    allowed = client.post("/transactions/borrow", json={"book_id": another_book.json()["id"], "member_id": member_id})
    assert allowed.status_code == 201
