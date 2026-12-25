import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

import app.models  # noqa: F401
from app.database.session import Base, get_db
from app.main import app


@pytest.fixture()
def client():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autocommit=False, autoflush=False)

    def override_get_db():
        db = TestingSession()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    yield TestClient(app)
    app.dependency_overrides.clear()
    engine.dispose()


@pytest.fixture()
def rp_id(client):
    """Builds building > floor > zone > reference point through the API and returns the point id."""
    building = client.post("/buildings", json={"name": "Test building"}).json()
    floor = client.post(
        f"/buildings/{building['id']}/floors",
        json={"level": 0, "width": 40, "height": 25},
    ).json()
    zone = client.post(
        f"/floors/{floor['id']}/zones",
        json={"name": "Main corridor", "zone_type": "corridor"},
    ).json()
    rp = client.post(
        f"/floors/{floor['id']}/reference-points",
        json={"zone_id": zone["id"], "x": 2, "y": 5, "label": "RP-01"},
    ).json()
    return rp["id"]