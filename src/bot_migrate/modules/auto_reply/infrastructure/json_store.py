import json
import logging
from collections.abc import Callable
from pathlib import Path
from typing import Any

log = logging.getLogger("migrate")


def _write(path: Path, data: dict[str, Any]) -> None:
    tmp = path.with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    tmp.replace(path)


class JsonStateStore:
    def __init__(self, path: Path) -> None:
        self._path = path

    def load(self) -> dict[str, Any]:
        if not self._path.exists():
            return {"enabled_owners": {}}
        try:
            with self._path.open(encoding="utf-8") as f:
                data = json.load(f)
            owners = data.get("enabled_owners") or {}
            return {"enabled_owners": {str(k): str(v) for k, v in owners.items()}}
        except Exception:
            log.exception("state.json o‘qib bo‘lmadi")
            return {"enabled_owners": {}}

    def save(self, state: dict[str, Any]) -> None:
        _write(self._path, state)


class JsonConfigStore:
    def __init__(self, path: Path, defaults: Callable[[], dict[str, Any]]) -> None:
        self._path = path
        self._defaults = defaults

    def load(self) -> dict[str, Any]:
        if not self._path.exists():
            cfg = self._defaults()
            self.save(cfg)
            return cfg
        with self._path.open(encoding="utf-8") as f:
            data = json.load(f)
        base = self._defaults()
        base.update(data)
        base["exclude_ids"] = [int(x) for x in base.get("exclude_ids", [])]
        base["admin_ids"] = [int(x) for x in base.get("admin_ids", [])]
        return base

    def save(self, config: dict[str, Any]) -> None:
        _write(self._path, config)
