"""Create this repo's custom properties in a HubSpot account, from config/properties.json.

Dry run (default): prints every request it would send. Nothing is changed.
    python src/hubspot_setup.py

Live run against a free HubSpot developer test account (recommended, never a production account first):
    export HUBSPOT_TOKEN=<private app token with crm.schemas.contacts.write and crm.schemas.companies.write>
    python src/hubspot_setup.py --apply

Workflows (routing, SLA alerts, product-qualified accounts) are built in HubSpot's workflow editor from the
specs in docs/workflows.md, because HubSpot's workflow API is limited. The scoring rules in config/scoring.yaml
map to a HubSpot lead score property with the same fit and engagement groups.
"""
import json
import os
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parents[1]
API = "https://api.hubapi.com/crm/v3/properties/{object}"


def requests_to_send():
    for p in json.loads((ROOT / "config" / "properties.json").read_text()):
        obj = p.pop("objectType", "contacts")
        yield obj, p


def main(apply=False):
    token = os.environ.get("HUBSPOT_TOKEN")
    if apply and not token:
        sys.exit("Set HUBSPOT_TOKEN to a private app token first, or run without --apply for a dry run.")
    for obj, body in requests_to_send():
        url = API.format(object=obj)
        if not apply:
            print(f"POST {url}\n{json.dumps(body, indent=2)}\n")
            continue
        r = requests.post(url, json=body, headers={"Authorization": f"Bearer {token}"}, timeout=30)
        if r.status_code == 409:
            print(f"exists   {obj}.{body['name']}")
        elif r.ok:
            print(f"created  {obj}.{body['name']}")
        else:
            print(f"failed   {obj}.{body['name']}: {r.status_code} {r.text[:200]}")


if __name__ == "__main__":
    main(apply="--apply" in sys.argv)
