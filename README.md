# Indoor Navigation Backend

API service for guiding blind / visually impaired users inside a building.
Receives Wi‑Fi (BLE ready) signal readings, estimates the user's position,
and returns an accessible route to a chosen destination.

## Quick Start

```bash
# 1. Install dependencies (already in backend/venv)
python -m pip install -r requirements.txt  # or use the provided venv

# 2. Create / recreate the SQLite database
cd backend
uvicorn app.main:app --reload   # serves on http://127.0.0.1:8000
```

The server will create `indoor_nav.db` the first time it runs.

## API Contract

All endpoints use **JSON** request/response bodies. Error responses follow
the pattern `{ "detail": "..." }` with the appropriate HTTP status code.

### Health Check

- `GET /health` → `{"status":"ok"}`

### Position Estimation

- `POST /position/estimate`
  - **Request**: `{ "floor_id": <int>, "readings": [{"source_id":"esp1","rssi":-55.0}, ...] }`
  - **Response** (200):
    ```json
    {
      "floor_id": 6,
      "zone_id": 1,
      "zone_name": "Main corridor",
      "x": 5.0,
      "y": 5.0,
      "confidence": 1.0
    }
    ```
  - **Errors**:
    - 404 — `Floor not found`
    - 409 — `No fingerprints stored for this floor yet`
    - 422 — `none of the readings comes from a known beacon` (or other validation error)

### Navigation Route

- `POST /navigation/route`
  - **Request**: `{ "floor_id": <int>, "x": <float>, "y": <float>, "destination_id": <int> }`
  - **Response** (200):
    ```json
    {
      "total_distance": 13.07,
      "waypoints": [
        {"x": 15.0, "y": 6.0, "label": "D"},
        {"x": 8.0,  "y": 5.0, "label": "B"},
        {"x": 2.0,  "y": 5.0, "label": "Room B12"}
      ]
    }
    ```
  - **Errors**:
    - 404 — `Floor not found` or `Destination not found`
    - 422 — `The destination is not on this floor`
    - 409 — `no accessible route` (no path respecting `is_accessible=False` edges)

### CRUD (Buildings, Floors, Zones, Reference Points, Nav Nodes/Edges, Destinations, Fingerprints)

- Standard Create/Read/Update/Delete operations under `/buildings`, `/floors/{id}`, etc.
- See the generated OpenAPI spec at `/docs` for full request/response schemas.

### Beacon Normalisation

- Source IDs are normalised to lowercase trimmed strings.
- MAC‑style IDs (e.g. `AA:BB:CC:DD:EE:01`) are kept as‑is; names are lowered.
- Valid RSSI range: -120 .. -1 dBm. A value of `0` is treated as "missing/unheard".

## Positioning Algorithm (Hybrid)

1. **ZoneClassifier** – KNeighborsClassifier with distance weighting predicts the zone
   and a confidence probability.
2. **knn_estimate** – Inverse‑distance weighted KNN over per‑reference‑point median vectors
   gives an (x, y) estimate.
3. **PositioningEngine** thresholds:
   - confidence >= 0.7 → use best zone only (`zone` method)
   - 0.4 <= confidence < 0.7 → also try runner‑up zones (`neighbor_zones` method)
   - confidence < 0.4 → search all fingerprint points (`global` method)

## Caching

- Per‑DB, per‑floor `PositioningEngine` cache (`WeakKeyDictionary` keyed by `db.get_bind()` +
  `threading.Lock`).
- Cache is invalidated after any fingerprint ingest, clear, reference‑point update/delete,
  zone/floor/building delete (see API code for details).
- Empty floors are **not** cached; the engine must be rebuilt when fingerprints are added.

## Error Codes

| Code | Meaning |
|------|---------|
| 200 | OK – request succeeded |
| 404 | Floor not found / Destination not found |
| 409 | No fingerprints on floor / No accessible route |
| 422 | Bad input (e.g. destination on another floor, unknown beacon) |

## Development

- Run tests: `.\venv\Scripts\python.exe -m pytest -q` (from `backend/`)
- Lint / format: follow the existing code style (black / ruff would be ideal,
  but the project uses a consistent hand‑written style).
- The OpenAPI spec is available at `http://127.0.0.1:8000/docs`.

## Known Limits

- The current Wi‑Fi fingerprint data (collected via `netsh wlan` on floor 6:
  rayen, aziz, hall, aouteiba) cannot separate some locations because of
  stale cached readings – the engine works, but real‑world accuracy requires
  BLE fingerprints from the friend's 3 ESP32 beacons (`CART_ESP32`, `CART_ESP32-2`,
  `CART_ESP32-3`).
- SQLite is used for MVP; PostgreSQL is planned for production.
