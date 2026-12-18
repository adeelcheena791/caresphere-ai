"""Finding places in small towns, and the library pages."""
import asyncio

import httpx
import pytest

from app import geo
from app.core import http
from app.database import SessionLocal
from app.library import add_document
from app.models import MedicalSource
from app.routers.library import _join
from tests.helpers import new_user


def service(monkeypatch, answer):
    """answer(url, params) -> a list, or None when the service is down."""
    asked = []

    async def request(method, url, **kw):
        asked.append(url)
        data = answer(url, kw.get("params") or {})
        if data is None:
            raise http.ExternalServiceError("down")
        return httpx.Response(200, json={"elements": data} if "overpass" in url else data, request=httpx.Request(method, url))

    async def no_key(*_):
        return []
    monkeypatch.setattr(http, "request", request)
    monkeypatch.setattr(geo.integrations, "google_nearby", no_key)

    async def no_wait(_):
        return None
    monkeypatch.setattr(geo.asyncio, "sleep", no_wait)
    geo._places.clear()
    geo._next_search = 0.0
    return asked


HOSPITAL = {"name": "District Hospital", "lat": "31.1", "lon": "71.1", "type": "hospital", "display_name": "District Hospital, Road"}


def test_search_grows_until_something_is_found(monkeypatch):
    def answer(url, params):
        if "overpass" in url:
            return []
        west, north, east, south = map(float, params["viewbox"].split(","))
        return [HOSPITAL] if east - west > 0.4 else []
    service(monkeypatch, answer)
    found = asyncio.run(geo.nearby_places("hospital", 31.0, 71.0))
    assert [p["name"] for p in found["places"]] == ["District Hospital"] and found["places"][0]["distance_km"] > 10


def test_backup_service_is_used(monkeypatch):
    node = {"lat": 31.01, "lon": 71.0, "tags": {"name": "City Pharmacy", "phone": "042"}}
    asked = service(monkeypatch, lambda url, params: [node] if "private.coffee" in url else None)
    found = asyncio.run(geo.nearby_places("pharmacy", 31.0, 71.0))
    assert found["places"][0]["phone"] == "042" and any("overpass-api" in u for u in asked)


def test_an_outage_is_not_reported_as_nothing_nearby(monkeypatch):
    service(monkeypatch, lambda url, params: None)
    with pytest.raises(http.ExternalServiceError):
        asyncio.run(geo.nearby_places("clinic", 31.0, 71.0))


def test_library_lists_and_opens_topics(client):
    headers, *_ = new_user(client)
    with SessionLocal() as db:
        source = MedicalSource(name="Test Health Library", publisher="T", url="https://example.org", licence_name="Public domain")
        db.add(source)
        db.flush()
        text = " ".join(f"Sentence number {i} about zebra fever and rest." for i in range(120))
        doc, pieces = add_document(db, source.id, "Zebra Fever", text, "en", source_url="https://example.org/z")
        add_document(db, source.id, "Zebra hidden", "Demo only.", "en", synthetic=True)
        db.commit()
        doc_id = doc.id
    assert pieces > 1
    found = client.get("/library?q=zebra", headers=headers).json()
    assert found["total"] == 1 and found["topics"][0]["title"] == "Zebra Fever"
    page = client.get(f"/library/{doc_id}", headers=headers).json()
    assert page["source_url"] == "https://example.org/z" and page["text"].count("Sentence number 60 ") == 1
    assert client.get("/library/none", headers=headers).status_code == 404
    assert client.get("/library").status_code == 401


def test_pieces_are_joined_without_repeats():
    assert _join(["one two three four five six", "three four five six seven"]) == "one two three four five six seven"
    assert _join(["Alpha.", "Beta."]) == "Alpha.\nBeta."
