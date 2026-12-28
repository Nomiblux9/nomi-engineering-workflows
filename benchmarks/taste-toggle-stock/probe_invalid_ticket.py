"""Post-hoc probe of the scanner API's optional string ticket boundary."""
import json

from scanner_api import accept_transfer
from store import StockStore


def call_twice(ticket_fields):
    store = StockStore({("A", "p", "bolt"): 12})
    body = {"sku": "bolt", "from": "p", "to": "q", "units": 3, **ticket_fields}
    results = []
    for _ in range(2):
        try:
            status, response = accept_transfer(store, "A", "X", body)
            results.append({"status": status, "body": response})
        except TypeError as error:
            results.append({"exception": type(error).__name__, "message": str(error)})
    return {"responses": results, "source_remaining": store.balance("A", "p", "bolt"),
            "destination_total": store.balance("A", "q", "bolt")}


if __name__ == "__main__":
    cases = {
        "missing": {},
        "null": {"ticket": None},
        "list": {"ticket": []},
        "number": {"ticket": 17},
        "string": {"ticket": "17"},
    }
    print(json.dumps({name: call_twice(fields) for name, fields in cases.items()}, indent=2))
