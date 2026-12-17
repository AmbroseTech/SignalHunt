import os
import tempfile
from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker

# Ensure test env before importing app
os.environ.setdefault("APP_ENV", "test")
os.environ.setdefault("AI_PROVIDER", "deterministic")
os.environ.setdefault("BILLING_MODE", "development")

from app.core.database import Base, get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models.user import Role, User, UserProfile  # noqa: E402
from app.security.passwords import hash_password  # noqa: E402
from app.security.rate_limit import rate_limiter  # noqa: E402
from app.services.seed import seed_base_data  # noqa: E402


@pytest.fixture(scope="function")
def db_session() -> Generator[Session, None, None]:
    rate_limiter.reset()
    fd, path = tempfile.mkstemp(suffix=".db")
    os.close(fd)
    engine = create_engine(f"sqlite:///{path}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    Base.metadata.create_all(bind=engine)

    session = TestingSessionLocal()
    seed_base_data(session)
    try:
        yield session
    finally:
        session.close()
        engine.dispose()
        if os.path.exists(path):
            os.remove(path)


@pytest.fixture(scope="function")
def client(db_session: Session) -> Generator[TestClient, None, None]:
    def _override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as tc:
        yield tc
    app.dependency_overrides.clear()


@pytest.fixture
def admin_headers(db_session: Session, client: TestClient) -> dict[str, str]:
    admin_role = db_session.scalar(select(Role).where(Role.name == "admin"))
    assert admin_role is not None
    admin = User(
        email="admin@example.com",
        password_hash=hash_password("AdminPass123!"),
        full_name="Test Admin",
        role_id=admin_role.id,
        is_active=True,
        is_verified=True,
    )
    db_session.add(admin)
    db_session.flush()
    db_session.add(UserProfile(user_id=admin.id, username="testadmin"))
    db_session.commit()

    resp = client.post("/api/v1/auth/login", json={"email": "admin@example.com", "password": "AdminPass123!"})
    assert resp.status_code == 200
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
