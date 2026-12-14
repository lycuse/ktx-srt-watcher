"""GitHub-only config/state storage for the self-hosted Actions runner.

The watch list is supplied as the WATCH_CONFIG_JSON repository secret.
Poll/dedup state is kept outside the checkout in a persistent runner workspace
file, so it survives subsequent scheduled jobs without Cloudflare KV.
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


class LocalStoreError(RuntimeError):
    """Private watch configuration or local poll state is unavailable."""


def _state_path() -> Path:
    raw = os.environ.get("WATCH_STATE_PATH") or ".watcher-state.json"
    return Path(raw).expanduser()


def fetch_config() -> dict[str, Any] | None:
    raw = os.environ.get("WATCH_CONFIG_JSON", "").strip()
    if not raw:
        raise LocalStoreError("WATCH_CONFIG_JSON secret is not set")
    try:
        config = json.loads(raw)
    except json.JSONDecodeError as e:
        raise LocalStoreError(f"WATCH_CONFIG_JSON is not valid JSON: {e}") from e
    if not isinstance(config, dict) or not isinstance(config.get("watches"), list):
        raise LocalStoreError("WATCH_CONFIG_JSON must be an object containing a watches array")
    return config if config["watches"] else None


def fetch_state() -> dict[str, Any]:
    path = _state_path()
    try:
        raw = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return {"last_run": None, "watches": {}}
    except OSError as e:
        raise LocalStoreError(f"cannot read local state: {e}") from e
    try:
        state = json.loads(raw)
        if isinstance(state, dict):
            return state
    except json.JSONDecodeError:
        pass
    # Losing dedup history may cause a repeat alert, but should not stop polling.
    return {"last_run": None, "watches": {}}


def push_state(state: dict[str, Any]) -> None:
    path = _state_path()
    tmp_name = None
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=str(path.parent))
        with os.fdopen(fd, "w", encoding="utf-8") as stream:
            json.dump(state, stream, ensure_ascii=False, separators=(",", ":"))
            stream.write("\\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp_name, path)
    except OSError as e:
        raise LocalStoreError(f"cannot write local state: {e}") from e
    finally:
        if tmp_name and os.path.exists(tmp_name):
            os.unlink(tmp_name)
