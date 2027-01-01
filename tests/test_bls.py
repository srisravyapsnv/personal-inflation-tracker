"""Tests for the BLS client using representative API responses."""

from decimal import Decimal as D
from unittest.mock import Mock

import pytest
import requests

from inflation_tracker.integrations.bls import (
    BLSError, BLSClient, FOOD_AT_HOME, compare_cpi, parse_response,
)


def response_payload():
    return {"status": "REQUEST_SUCCEEDED", "Results": {"series": [
        {"seriesID": FOOD_AT_HOME, "data": [
            {"year": "2024", "period": "M01", "value": "300.0"},
            {"year": "2024", "period": "M02", "value": "306.0"},
            {"year": "2024", "period": "M13", "value": "303.0"},
            {"year": "2024", "period": "M03", "value": "-"},
        ]}
    ]}}


def test_parse_and_compare_exact_months():
    values = parse_response(response_payload())
    assert values == {"2024-01": D("300"), "2024-02": D("306")}
    assert compare_cpi(values, "2024-01", "2024-02").change_pct == D(2)
    assert compare_cpi(values, "2024-01", "2024-03") is None


@pytest.mark.parametrize("payload", [None, {}, {"status": "REQUEST_FAILED"},
                                     {"status": "REQUEST_SUCCEEDED", "Results": {}}])
def test_unexpected_responses(payload):
    with pytest.raises(BLSError):
        parse_response(payload)


def test_fetch_caches_and_splits_years(monkeypatch):
    post = Mock()
    post.return_value.json.return_value = response_payload()
    monkeypatch.setattr(requests, "post", post)
    monkeypatch.delenv("BLS_API_KEY", raising=False)
    client = BLSClient()
    assert client.fetch(2015, 2024)["2024-01"] == D(300)
    assert client.fetch(2015, 2024)["2024-02"] == D(306)
    assert post.call_count == 1
    assert post.call_args.kwargs["json"]["seriesid"] == [FOOD_AT_HOME]
    client.fetch(2010, 2024)
    assert post.call_count == 3


def test_api_failure_is_reported(monkeypatch):
    monkeypatch.setattr(requests, "post", Mock(side_effect=requests.Timeout()))
    with pytest.raises(BLSError, match="unavailable"):
        BLSClient().fetch(2024, 2024)


def test_invalid_year_range():
    with pytest.raises(ValueError):
        BLSClient().fetch(2025, 2024)


def test_rate_limit_is_reported(monkeypatch):
    response = Mock(status_code=429)
    monkeypatch.setattr(requests, "post", Mock(return_value=response))
    with pytest.raises(BLSError, match="request limit"):
        BLSClient().fetch(2024, 2024)
