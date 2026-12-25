from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.crud import fingerprint as crud
from app.crud import reference_point as rp_crud
from app.database.session import get_db
from app.schemas.fingerprint import FingerprintIngest, FingerprintIngestResult, FingerprintRead

router = APIRouter(tags=["Fingerprints"])


@router.post("/fingerprints", response_model=FingerprintIngestResult, status_code=status.HTTP_201_CREATED)
def ingest_fingerprints(data: FingerprintIngest, db: Session = Depends(get_db)):
    if rp_crud.get_reference_point(db, data.reference_point_id) is None:
        raise HTTPException(status_code=404, detail="Reference point not found")
    added = crud.add_samples(db, data.reference_point_id, data.samples)
    return FingerprintIngestResult(
        reference_point_id=data.reference_point_id,
        samples_added=len(data.samples),
        fingerprints_added=added,
    )


@router.get("/reference-points/{rp_id}/fingerprints", response_model=List[FingerprintRead])
def list_fingerprints(rp_id: int, db: Session = Depends(get_db)):
    if rp_crud.get_reference_point(db, rp_id) is None:
        raise HTTPException(status_code=404, detail="Reference point not found")
    return crud.get_fingerprints(db, rp_id)


@router.delete("/reference-points/{rp_id}/fingerprints", status_code=status.HTTP_204_NO_CONTENT)
def clear_fingerprints(rp_id: int, db: Session = Depends(get_db)):
    if rp_crud.get_reference_point(db, rp_id) is None:
        raise HTTPException(status_code=404, detail="Reference point not found")
    crud.delete_fingerprints(db, rp_id)