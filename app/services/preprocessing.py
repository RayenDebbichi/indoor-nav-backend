from collections import defaultdict
from typing import Dict, Iterable, List, Tuple

import numpy as np

from app.utils.signal import is_valid_rssi, normalize_source_id

MISSING_RSSI = -100.0  # value for a beacon that was not heard (never 0)


def aggregate_scans(readings: Iterable[Tuple[str, float]]) -> Dict[str, float]:
    """Several (source_id, rssi) readings -> one median RSSI per source."""
    by_source = defaultdict(list)
    for source_id, rssi in readings:
        if not is_valid_rssi(rssi):
            continue  # impossible value (0, positive, below -120): ignore it
        by_source[normalize_source_id(source_id)].append(rssi)
    return {source: float(np.median(values)) for source, values in by_source.items()}


def build_vector(rssi_by_source: Dict[str, float], sources: List[str]) -> np.ndarray:
    """Fixed-order vector. Sources that were not heard get MISSING_RSSI.
    Sources not in `sources` (unknown beacons) are ignored."""
    return np.array([rssi_by_source.get(s, MISSING_RSSI) for s in sources], dtype=float)
