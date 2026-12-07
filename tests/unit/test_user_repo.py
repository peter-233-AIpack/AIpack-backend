from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.repositories.user_repo import UserRepository


def test_soft_delete_and_reregister_same_email_multiple_times(db_session: Session) -> None:
    repo = UserRepository()

    # 1st registration & soft delete
    user1 = repo.create(
        db_session,
        username="alice1",
        email="alice@example.com",
        password_hash="hash1",
    )
    db_session.commit()
    assert repo.get_active_by_email(db_session, "alice@example.com") is not None

    assert repo.soft_delete(db_session, user1.user_id, deleted_at=datetime.now(UTC)) is True
    db_session.commit()
    assert repo.get_active_by_email(db_session, "alice@example.com") is None
    assert repo.get_active_by_id(db_session, user1.user_id) is None

    # 2nd registration & 2nd soft delete (previously caused duplicate key conflict!)
    user2 = repo.create(
        db_session,
        username="alice2",
        email="alice@example.com",
        password_hash="hash2",
    )
    db_session.commit()
    assert user2.user_id != user1.user_id
    assert repo.get_active_by_email(db_session, "alice@example.com") is not None

    assert repo.soft_delete(db_session, user2.user_id, deleted_at=datetime.now(UTC)) is True
    db_session.commit()
    assert repo.get_active_by_email(db_session, "alice@example.com") is None

    # 3rd registration still succeeds cleanly
    user3 = repo.create(
        db_session,
        username="alice3",
        email="alice@example.com",
        password_hash="hash3",
    )
    db_session.commit()
    active = repo.get_active_by_email(db_session, "alice@example.com")
    assert active is not None
    assert active.user_id == user3.user_id
