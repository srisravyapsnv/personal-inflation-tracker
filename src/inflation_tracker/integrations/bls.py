"""Retrieve monthly US CPI for food at home from the BLS public API."""

import os
import time
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
import requests

BLS_URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
FOOD_AT_HOME = "CUUR0000SAF11"


class BLSError(RuntimeError):
    """Official CPI observations could not be retrieved."""


@dataclass(frozen=True)
class CPIChange:
    start_month: str
    end_month: str
    change_pct: Decimal


def compare_cpi(values: dict[str, Decimal], start: str, end: str) -> CPIChange | None:
    """Compare only the exact requested months."""
    if start not in values or end not in values or values[start] <= 0 or values[end] <= 0:
        return None
    return CPIChange(start, end, (values[end] / values[start] - 1) * 100)


def parse_response(payload: dict) -> dict[str, Decimal]:
    """Read monthly observations, excluding annual averages and invalid values."""
    if not isinstance(payload, dict) or payload.get("status") != "REQUEST_SUCCEEDED":
        raise BLSError("BLS did not return a successful response. Try again later.")
    try:
        series = next(s for s in payload["Results"]["series"] if s["seriesID"] == FOOD_AT_HOME)
        values = {}
        for row in series["data"]:
            period = row["period"]
            if period not in {f"M{i:02d}" for i in range(1, 13)}:
                continue
            try:
                value = Decimal(row["value"])
                year = int(row["year"])
            except (ValueError, InvalidOperation):
                continue
            if value.is_finite() and value > 0:
                values[f"{year:04d}-{int(period[1:]):02d}"] = value
        return dict(sorted(values.items()))
    except (KeyError, TypeError, StopIteration) as exc:
        raise BLSError("BLS returned an unexpected response.") from exc


class BLSClient:
    """Fetch CPI in ten-year windows with a short in-memory cache."""

    def __init__(self, ttl_seconds: int = 3600):
        self.ttl_seconds = ttl_seconds
        self._cache: dict[tuple[int, int], tuple[float, dict[str, Decimal]]] = {}

    def fetch(self, start_year: int, end_year: int) -> dict[str, Decimal]:
        """Return monthly food-at-home CPI observations for an inclusive year range."""
        if start_year < 1913 or end_year < start_year or end_year - start_year > 19:
            raise ValueError("Choose a valid range of up to 20 years.")
        key = (start_year, end_year)
        cached = self._cache.get(key)
        if cached and time.monotonic() - cached[0] < self.ttl_seconds:
            return dict(cached[1])
        result = {}
        for first in range(start_year, end_year + 1, 10):
            body = {
                "seriesid": [FOOD_AT_HOME], "startyear": str(first),
                "endyear": str(min(first + 9, end_year)),
            }
            registration_key = os.environ.get("BLS_API_KEY")
            if registration_key:
                body["registrationkey"] = registration_key
            try:
                response = requests.post(BLS_URL, json=body, timeout=20)
                if response.status_code == 429:
                    raise BLSError("BLS request limit reached. Try again later.")
                response.raise_for_status()
                result.update(parse_response(response.json()))
            except (requests.RequestException, ValueError) as exc:
                raise BLSError("BLS is unavailable or returned an unreadable response. Try again later.") from exc
        self._cache[key] = (time.monotonic(), result)
        return dict(result)
