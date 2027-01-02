"""Thin Apify REST client: run an actor, wait, fetch its dataset.

Actor IDs and input templates live in config/apify_actors.json, so when an actor
renames an input field you fix JSON, not code.
"""
from __future__ import annotations

import copy
import time

from .common import ClipperError, http_json, load_config, require_env

API = "https://api.apify.com/v2"
TERMINAL_OK = "SUCCEEDED"
RUNNING = ("READY", "RUNNING")


class Apify:
    def __init__(self, token: str | None = None):
        token = token or require_env(
            "APIFY_TOKEN", "Get it at https://console.apify.com/settings/integrations (Personal API token).")
        self.headers = {"Authorization": f"Bearer {token}"}

    def run_actor(self, actor_id: str, run_input: dict, *, max_wait_s: int = 1800) -> list[dict]:
        """Start an actor run, wait for it, return its default dataset items."""
        aid = actor_id.replace("/", "~")
        run = http_json("POST", f"{API}/acts/{aid}/runs", headers=self.headers, json_body=run_input)["data"]
        run_id, dataset_id, status = run["id"], run["defaultDatasetId"], run["status"]
        print(f"  apify: started {actor_id} run {run_id}")
        deadline = time.time() + max_wait_s
        while status in RUNNING:
            if time.time() > deadline:
                raise ClipperError(f"Apify run {run_id} still {status} after {max_wait_s}s — "
                                   f"check https://console.apify.com/actors/runs/{run_id}")
            data = http_json("GET", f"{API}/actor-runs/{run_id}", headers=self.headers,
                             params={"waitForFinish": 60}, timeout=90)["data"]
            status = data["status"]
        if status != TERMINAL_OK:
            raise ClipperError(f"Apify run {run_id} ended with status {status}. "
                               f"Open https://console.apify.com/actors/runs/{run_id} for the log.")
        items = self.dataset_items(dataset_id)
        print(f"  apify: {actor_id} returned {len(items)} items")
        return items

    def dataset_items(self, dataset_id: str, page: int = 1000) -> list[dict]:
        items: list[dict] = []
        offset = 0
        while True:
            batch = http_json("GET", f"{API}/datasets/{dataset_id}/items", headers=self.headers,
                              params={"clean": "true", "format": "json", "offset": offset, "limit": page})
            if not batch:
                break
            items.extend(batch)
            offset += len(batch)
            if len(batch) < page:
                break
        return items

    def run_template(self, template_name: str, **values) -> list[dict]:
        cfg = load_config("apify_actors.json")
        if template_name not in cfg:
            raise ClipperError(f"No Apify template '{template_name}' in config/apify_actors.json")
        tpl = cfg[template_name]
        return self.run_actor(tpl["actor"], fill_template(tpl["input"], values))


def fill_template(obj, values: dict):
    """Replace string placeholders like "{urls}" (whole value) with real values."""
    obj = copy.deepcopy(obj)
    if isinstance(obj, dict):
        return {k: fill_template(v, values) for k, v in obj.items()}
    if isinstance(obj, list):
        return [fill_template(v, values) for v in obj]
    if isinstance(obj, str) and obj.startswith("{") and obj.endswith("}") and obj[1:-1] in values:
        return values[obj[1:-1]]
    return obj
