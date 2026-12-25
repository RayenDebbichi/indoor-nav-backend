from dataclasses import dataclass
from typing import Iterable, List, Optional, Tuple

import numpy as np

from app.services.knn_service import FingerprintSet, SampleSet, ZoneClassifier, knn_estimate
from app.services.preprocessing import aggregate_scans, build_vector

CONFIDENT = 0.7    # at or above: trust the best zone only
MINIMUM = 0.4      # between MINIMUM and CONFIDENT: also look at runner-up zones
RUNNER_UP = 0.1    # a runner-up zone needs at least this probability


@dataclass
class PositionResult:
    zone_id: int
    x: float
    y: float
    confidence: float   # stage 1 probability of the best zone, 0 to 1
    method: str         # "zone", "neighbor_zones" or "global"


def subset_by_zones(fp_set: FingerprintSet, zone_ids: List[int]) -> FingerprintSet:
    keep = np.array([i for i, z in enumerate(fp_set.zone_ids) if z in zone_ids], dtype=int)
    return FingerprintSet(
        sources=fp_set.sources,
        vectors=fp_set.vectors[keep],
        point_ids=[fp_set.point_ids[i] for i in keep],
        positions=fp_set.positions[keep],
        zone_ids=[fp_set.zone_ids[i] for i in keep],
    )


class PositioningEngine:
    """Hybrid positioning for one floor: zone first, then KNN inside the candidate zones."""

    def __init__(self, fp_set: FingerprintSet, sample_set: SampleSet, k_zone: int = 5, k_position: int = 3):
        if fp_set.sources != sample_set.sources:
            raise ValueError("fingerprint set and sample set use different beacons")
        self.fp_set = fp_set
        self.sources = fp_set.sources
        self.k_position = k_position
        self.zone_model = ZoneClassifier(k=k_zone).fit(sample_set)

    def estimate(self, readings: Iterable[Tuple[str, float]]) -> PositionResult:
        rssi_by_source = aggregate_scans(readings)
        if not any(s in rssi_by_source for s in self.sources):
            raise ValueError("none of the readings comes from a known beacon")
        query = build_vector(rssi_by_source, self.sources)

        zone = self.zone_model.estimate(query)

        candidates: Optional[List[int]]
        if zone.confidence >= CONFIDENT:
            candidates, method = [zone.zone_id], "zone"
        elif zone.confidence >= MINIMUM:
            candidates = [z for z, p in zone.ranking if z == zone.zone_id or p >= RUNNER_UP]
            method = "neighbor_zones"
        else:
            candidates, method = None, "global"

        fp = self.fp_set if candidates is None else subset_by_zones(self.fp_set, candidates)
        if len(fp.point_ids) == 0:
            fp, method = self.fp_set, "global"

        result = knn_estimate(fp, query, k=self.k_position)
        return PositionResult(
            zone_id=zone.zone_id, x=result.x, y=result.y,
            confidence=zone.confidence, method=method,
        )
