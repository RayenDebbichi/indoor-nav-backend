from dataclasses import dataclass
from typing import List, Tuple

import numpy as np
from sklearn.neighbors import KNeighborsClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

EPS = 1e-6  # avoids dividing by zero when a reading matches a point exactly


@dataclass
class FingerprintSet:
    sources: List[str]          # beacon order of the columns
    vectors: np.ndarray         # (n_points, n_sources) median RSSI per reference point
    point_ids: List[int]
    positions: np.ndarray       # (n_points, 2) x, y in meters
    zone_ids: List[int]


@dataclass
class KnnResult:
    x: float
    y: float
    neighbor_ids: List[int]     # reference point ids, nearest first
    distances: List[float]      # signal distance in dB


def knn_estimate(fp_set: FingerprintSet, query: np.ndarray, k: int = 3) -> KnnResult:
    """Distance-weighted KNN over the reference points."""
    if len(fp_set.point_ids) == 0:
        raise ValueError("no fingerprints available")

    distances = np.linalg.norm(fp_set.vectors - query, axis=1)
    k = min(k, len(distances))
    order = np.argsort(distances, kind="stable")[:k]

    weights = 1.0 / (distances[order] + EPS)
    xy = (fp_set.positions[order] * weights[:, None]).sum(axis=0) / weights.sum()

    return KnnResult(
        x=float(xy[0]),
        y=float(xy[1]),
        neighbor_ids=[fp_set.point_ids[i] for i in order],
        distances=[float(distances[i]) for i in order],
    )


@dataclass
class SampleSet:
    sources: List[str]
    vectors: np.ndarray         # (n_samples, n_sources), one row per scan
    zone_ids: List[int]         # zone of each row
    point_ids: List[int]        # reference point of each row


@dataclass
class ZoneEstimate:
    zone_id: int
    confidence: float                       # probability of the best zone, 0 to 1
    ranking: List[Tuple[int, float]]        # (zone_id, probability), best first


class ZoneClassifier:
    """Stage 1: which zone is the user in? KNN classifier with a probability per zone."""

    def __init__(self, k: int = 5, scale: bool = True):
        self.k = k
        self.scale = scale
        self.sources: List[str] = []
        self._model = None

    def fit(self, samples: SampleSet) -> "ZoneClassifier":
        if len(samples.zone_ids) == 0:
            raise ValueError("no samples available")
        k = min(self.k, len(samples.zone_ids))
        steps = [StandardScaler()] if self.scale else []
        steps.append(KNeighborsClassifier(n_neighbors=k, weights="distance"))
        self._model = make_pipeline(*steps)
        self._model.fit(samples.vectors, samples.zone_ids)
        self.sources = samples.sources
        return self

    def estimate(self, query: np.ndarray) -> ZoneEstimate:
        if self._model is None:
            raise RuntimeError("call fit() first")
        probabilities = self._model.predict_proba(query.reshape(1, -1))[0]
        zones = [int(z) for z in self._model.classes_]
        ranking = sorted(zip(zones, (float(p) for p in probabilities)), key=lambda t: (-t[1], t[0]))
        return ZoneEstimate(zone_id=ranking[0][0], confidence=ranking[0][1], ranking=ranking)