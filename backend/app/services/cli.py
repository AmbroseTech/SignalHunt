"""CLI utilities for SignalHunt database seeding and admin provisioning."""
import os
import sys

from sqlalchemy import select

from app.core.database import SessionLocal
from app.models.user import Role, User, UserProfile
from app.security.passwords import hash_password
from app.services.seed import seed_base_data, seed_sample_dataset


def cmd_seed_base() -> None:
    db = SessionLocal()
    try:
        seed_base_data(db)
        print("Base reference data seeded.")
    finally:
        db.close()


def cmd_seed_sample() -> None:
    db = SessionLocal()
    try:
        result = seed_sample_dataset(db)
        print(f"Sample dataset loaded: {result}")
    finally:
        db.close()


def cmd_create_admin() -> None:
    email = os.environ.get("ADMIN_EMAIL", "admin@signalhunt.example").strip().lower()
    password = os.environ.get("ADMIN_PASSWORD", "ChangeMeAdmin123!")
    full_name = os.environ.get("ADMIN_NAME", "SignalHunt Admin")

    db = SessionLocal()
    try:
        seed_base_data(db)
        admin_role = db.scalar(select(Role).where(Role.name == "admin"))
        assert admin_role is not None
        existing = db.scalar(select(User).where(User.email == email))
        if existing:
            existing.role_id = admin_role.id
            existing.is_active = True
            existing.is_verified = True
            db.commit()
            print(f"Updated existing user {email} to admin role.")
            return
        user = User(
            email=email,
            password_hash=hash_password(password),
            full_name=full_name,
            role_id=admin_role.id,
            is_active=True,
            is_verified=True,
        )
        db.add(user)
        db.flush()
        db.add(UserProfile(user_id=user.id, username="admin", is_public=False))
        db.commit()
        print(f"Created admin user: {email}")
    finally:
        db.close()


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "seed-base":
        cmd_seed_base()
    elif cmd == "seed-sample":
        cmd_seed_sample()
    elif cmd == "create-admin":
        cmd_create_admin()
    else:
        print("Usage: python -m app.services.cli [seed-base|seed-sample|create-admin]")
        sys.exit(1)
