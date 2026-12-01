import getpass

from sqlalchemy import select

from . import models
from .database import SessionLocal
from .security import hash_password
from .schemas import UserCreate
from pydantic import ValidationError


def main():
    username = input("Admin username: ").strip().lower()
    password = getpass.getpass("Password (min 8 characters): ")
    try:
        account = UserCreate(username=username, password=password)
    except ValidationError:
        raise SystemExit("Use a username of 3-50 characters and password of 8-128 characters") from None
    username = account.username
    with SessionLocal() as db:
        if db.scalar(select(models.User).where(models.User.username == username)):
            raise SystemExit("That username already exists")
        db.add(
            models.User(
                username=username,
                password_hash=hash_password(password),
                role=models.Role.admin,
            )
        )
        db.commit()
    print(f"Admin '{username}' created")


if __name__ == "__main__":
    main()
