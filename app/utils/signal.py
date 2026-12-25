import re

MIN_RSSI = -120   # weaker than this is not a real reading
MAX_RSSI = -1     # 0 would mean "missing", never valid

_MAC_RE = re.compile(r"^[0-9A-F]{12}$")


def normalize_source_id(raw: str) -> str:
    """MAC addresses become AA:BB:CC:DD:EE:01. Names like 'esp1' are just trimmed and lowercased."""
    value = raw.strip()
    if not value:
        raise ValueError("source_id cannot be empty")
    compact = re.sub(r"[:\-.\s]", "", value).upper()
    if _MAC_RE.match(compact):
        return ":".join(compact[i:i + 2] for i in range(0, 12, 2))
    return value.lower()


def is_valid_rssi(rssi: float) -> bool:
    return MIN_RSSI <= rssi <= MAX_RSSI