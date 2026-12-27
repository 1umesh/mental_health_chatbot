from models import Message, Telegram_User
from sqlalchemy.orm import Session
from sqlalchemy.dialects.postgresql import insert

from database import sessionlocal

def ensure_user(db: Session, telegram_id: int, first_name: str | None = None) -> None:
    # creates the row if missing; does nothing if it already exists
    db.execute(
        insert(Telegram_User)
        .values(telegram_id=telegram_id, first_name=first_name)
        .on_conflict_do_nothing(index_elements=["telegram_id"])
    )


def archive_task(telegram_id: int, first_name: str | None, user_text: str, reply: str):
    try:
        with sessionlocal() as db:
            ensure_user(db, telegram_id, first_name)      # 1. user first
            db.add_all([                                  # 2. then messages
                Message(telegram_id=telegram_id, role="user", text=user_text),
                Message(telegram_id=telegram_id, role="model", text=reply),
            ])
            db.commit()                                   # both in one commit
    except Exception as e:
        print("archive failed:", repr(e))