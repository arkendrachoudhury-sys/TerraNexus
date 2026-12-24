from datetime import date
from pathlib import Path
from types import SimpleNamespace

import pytest
import requests
from pystac_client import Client
from remote_sensing.ingestion.stac_client import (
    AssetDownloadError,
    cache_asset,
    load_stac_item,
    open_catalog,
    query_catalog,
    summarize_item,
)

FIXTURE = Path(__file__).parent / "fixtures" / "synthetic_stac_item.json"


def test_catalog_initialization_without_network(monkeypatch) -> None:
    expected = object()

    def open_local_catalog(cls, url):
        assert url == "https://catalog.example.invalid/stac"
        return expected

    monkeypatch.setattr(Client, "open", classmethod(open_local_catalog))
    assert open_catalog("https://catalog.example.invalid/stac") is expected


def test_local_stac_item_parsing_and_provenance_redacts_signed_query() -> None:
    item = load_stac_item(FIXTURE)
    summary = summarize_item(item, "https://catalog.example.invalid/stac")

    assert summary.item_id == "synthetic-fixture-not-observation"
    assert summary.collection_id == "synthetic-test-collection"
    assert summary.license == "proprietary"
    assert summary.assets["B04"]["href"] == ("https://assets.example.invalid/synthetic.tif")
    assert "never-log-this" not in str(summary)


def test_stac_search_uses_bounds_and_cloud_filter_without_live_network(monkeypatch) -> None:
    item = load_stac_item(FIXTURE)
    cloudy_item = item.clone()
    cloudy_item.properties["eo:cloud_cover"] = 80
    captured = {}

    class FakeSearch:
        def items(self):
            return iter((item, cloudy_item))

    class FakeCatalog:
        def get_collection(self, collection_id):
            assert collection_id == "sentinel-2-l2a"
            return SimpleNamespace(license="CC-BY-4.0")

        def search(self, **kwargs):
            captured.update(kwargs)
            return FakeSearch()

    monkeypatch.setattr(Client, "open", classmethod(lambda cls, url: FakeCatalog()))
    result = query_catalog(
        "sentinel2",
        item.geometry,
        (date(2020, 1, 1), date(2020, 1, 31)),
        cloud_cover_max=20,
    )

    assert len(result.items) == 1
    assert result.collection_license == "CC-BY-4.0"
    assert captured["collections"] == ["sentinel-2-l2a"]
    assert captured["datetime"] == "2020-01-01T00:00:00+00:00/2020-01-31T00:00:00+00:00"
    assert captured["max_items"] == 100


class FakeResponse:
    def __init__(self, chunks, *, content_length, url="https://assets.example.invalid/item.tif"):
        self.chunks = chunks
        self.headers = {"Content-Length": str(content_length)}
        self.url = url

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        return None

    def raise_for_status(self):
        return None

    def iter_content(self, chunk_size):
        return iter(self.chunks)


def test_asset_cache_requires_limit_and_hashes_explicit_download(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(
        requests,
        "get",
        lambda *args, **kwargs: FakeResponse([b"abc"], content_length=3),
    )
    cached = cache_asset(
        "https://assets.example.invalid/item.tif?sig=private",
        cache_dir=tmp_path,
        item_id="test/item",
        asset_key="B04",
        max_bytes=3,
    )
    assert cached.path.read_bytes() == b"abc"
    assert cached.size_bytes == 3
    assert cached.sha256 == "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    with pytest.raises(ValueError, match="positive"):
        cache_asset(
            "https://assets.example.invalid/item.tif",
            cache_dir=tmp_path,
            item_id="test",
            asset_key="B04",
            max_bytes=0,
        )


def test_asset_cache_rejects_download_larger_than_limit(monkeypatch, tmp_path) -> None:
    monkeypatch.setattr(
        requests,
        "get",
        lambda *args, **kwargs: FakeResponse([b"abcd"], content_length=4),
    )
    with pytest.raises(AssetDownloadError, match="download limit"):
        cache_asset(
            "https://assets.example.invalid/item.tif",
            cache_dir=tmp_path,
            item_id="test",
            asset_key="B04",
            max_bytes=3,
        )
    assert list(tmp_path.iterdir()) == []
