import argparse
import csv
import sys
from collections import defaultdict

from sqlalchemy import func

from app.crud import fingerprint as crud
from app.crud import reference_point as rp_crud
from app.crud import zone as zone_crud
from app.database.session import SessionLocal
from app.models.reference_point import ReferencePoint
from app.schemas.fingerprint import SampleIn
from app.schemas.reference_point import ReferencePointCreate

SOURCES = ["esp1", "esp2", "esp3"]
DEFAULT_CSV = r"D:\indoor-nav\Indoor-navigationSystem\FingerPrints\wifi_fingerprints.csv"

# Where each location typed during collection is on the map.
# name in lowercase -> (zone_id, x in meters, y in meters). Edit with your real values.
LOCATIONS = {
    "rayen": (1, 2.0, 5.0),
    "hall": (1, 8.0, 5.0),
    "aouteiba": (2, 12.0, 3.0),
    "aziz": (2, 15.0, 6.0),
}


def read_csv(path):
    samples_by_location = defaultdict(list)
    no_signal = 0
    bad_rows = []

    with open(path, newline="", encoding="utf-8") as f:
        # line 1 is the header, so data starts at line 2
        for line_number, row in enumerate(csv.DictReader(f), start=2):
            location = (row.get("location") or "").strip()
            try:
                readings = []
                for source in SOURCES:
                    value = (row.get(source) or "").strip()
                    if value:  # empty cell = beacon not heard = no reading
                        readings.append({"source_id": source, "rssi": float(value)})
                if not readings:
                    no_signal += 1
                    continue
                samples_by_location[location].append(SampleIn(readings=readings))
            except ValueError as error:
                bad_rows.append((line_number, location, str(error).splitlines()[0]))
    return samples_by_location, no_signal, bad_rows


def find_or_create_point(db, location):
    """Return the reference point id for this location, creating it from LOCATIONS if needed."""
    matches = (
        db.query(ReferencePoint)
        .filter(func.lower(ReferencePoint.label) == location.lower())
        .all()
    )
    if len(matches) == 1:
        return matches[0].id
    if len(matches) > 1:
        print(f"Location '{location}': {len(matches)} reference points share this label. Delete the extra ones.")
        sys.exit(1)

    if location.lower() not in LOCATIONS:
        print(f"Location '{location}' has no reference point and is not in LOCATIONS. "
              "Add it there as (zone_id, x, y).")
        sys.exit(1)
    zone_id, x, y = LOCATIONS[location.lower()]
    zone = zone_crud.get_zone(db, zone_id)
    if zone is None:
        print(f"Zone {zone_id} (for '{location}') does not exist. Fix LOCATIONS.")
        sys.exit(1)
    rp = rp_crud.create_reference_point(
        db, zone.floor_id, ReferencePointCreate(zone_id=zone_id, x=x, y=y, label=location)
    )
    print(f"Created reference point {rp.id} for '{location}' at ({x}, {y})")
    return rp.id


def main(path: str) -> None:
    samples_by_location, no_signal, bad_rows = read_csv(path)

    db = SessionLocal()
    try:
        for location, samples in samples_by_location.items():
            rp_id = find_or_create_point(db, location)
            crud.delete_fingerprints(db, rp_id)  # re-running replaces the data
            added = crud.add_samples(db, rp_id, samples)
            print(f"{location} (point {rp_id}): {len(samples)} samples, {added} readings imported")
    finally:
        db.close()

    if no_signal:
        print(f"Skipped {no_signal} rows where no beacon was heard")
    for line_number, location, message in bad_rows:
        print(f"Skipped line {line_number} ({location}): bad value -> {message}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Import a fingerprint CSV")
    parser.add_argument("csv_path", nargs="?", default=DEFAULT_CSV)
    main(parser.parse_args().csv_path)