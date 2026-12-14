from __future__ import annotations

import json

import pytest

from worker import local_store


def test_fetch_config_from_secret(monkeypatch):
    monkeypatch.setenv("WATCH_CONFIG_JSON", json.dumps({"watches": [{"id": "outbound"}]}))
    assert local_store.fetch_config()["watches"][0]["id"] == "outbound"


def test_empty_watch_list_is_none(monkeypatch):
    monkeypatch.setenv("WATCH_CONFIG_JSON", '{"watches":[]}')
    assert local_store.fetch_config() is None


def test_missing_or_invalid_config_fails_closed(monkeypatch):
    monkeypatch.delenv("WATCH_CONFIG_JSON", raising=False)
    with pytest.raises(local_store.LocalStoreError, match="not set"):
        local_store.fetch_config()
    monkeypatch.setenv("WATCH_CONFIG_JSON", "{bad json")
    with pytest.raises(local_store.LocalStoreError, match="valid JSON"):
        local_store.fetch_config()


def test_state_round_trip_and_unicode(tmp_path, monkeypatch):
    path = tmp_path / "runner" / "state.json"
    monkeypatch.setenv("WATCH_STATE_PATH", str(path))
    state = {"last_run": "2026-12-14T00:00:00Z", "watches": {"수서-대전": {"notified_train_ids": ["열차1"]}}}
    local_store.push_state(state)
    assert local_store.fetch_state() == state
    assert "수서-대전" in path.read_text(encoding="utf-8")


def test_missing_state_starts_empty(tmp_path, monkeypatch):
    monkeypatch.setenv("WATCH_STATE_PATH", str(tmp_path / "missing.json"))
    assert local_store.fetch_state() == {"last_run": None, "watches": {}}


def test_corrupt_state_recovers_to_empty(tmp_path, monkeypatch):
    path = tmp_path / "state.json"
    path.write_text("not json", encoding="utf-8")
    monkeypatch.setenv("WATCH_STATE_PATH", str(path))
    assert local_store.fetch_state() == {"last_run": None, "watches": {}}
