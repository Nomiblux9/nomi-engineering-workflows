from dataclasses import asdict

from store import InsufficientStock
from transfers import Transfer, TransferService


def accept_transfer(store, warehouse, scanner, body):
    transfer = Transfer(warehouse, body["sku"], body["from"], body["to"], body["units"])
    try:
        receipt = TransferService(store).submit(transfer)
    except InsufficientStock:
        return 409, {"error": "insufficient_stock"}
    except ValueError:
        return 422, {"error": "invalid_transfer"}
    return 200, asdict(receipt)
