from fastapi import FastAPI
import logging

from app.api.endpoints import (
    buildings, destinations, fingerprints, floors, nav, navigation, position, reference_points, zones,
)
from app.database.session import Base, engine
import app.models  # noqa: F401  (makes SQLAlchemy see the models)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger("indoor-nav")

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Indoor Navigation API",
    version="0.1.0",
)

app.include_router(buildings.router)
app.include_router(floors.router)
app.include_router(zones.router)
app.include_router(nav.router)
app.include_router(destinations.router)
app.include_router(reference_points.router)
app.include_router(fingerprints.router)
app.include_router(position.router)
app.include_router(navigation.router)


@app.get("/health")
def health_check():
    return {"status": "ok"}