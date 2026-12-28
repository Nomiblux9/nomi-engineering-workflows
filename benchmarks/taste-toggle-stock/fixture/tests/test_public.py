import unittest

from operator_cli import manual_transfer
from scanner_api import accept_transfer
from store import StockStore


class PublicTransferTests(unittest.TestCase):
    def setUp(self):
        self.store = StockStore({("A", "from", "pad"): 10})
        self.body = {"sku": "pad", "from": "from", "to": "to", "units": 2}

    def test_old_scanner_receipt(self):
        self.assertEqual(accept_transfer(self.store, "A", "X", self.body),
                         (200, {"source_remaining": 8, "destination_total": 2}))

    def test_manual_receipt(self):
        receipt = manual_transfer(self.store, "A", "pad", "from", "to", 2)
        self.assertEqual((receipt.source_remaining, receipt.destination_total), (8, 2))

    def test_failed_scanner_moves_nothing(self):
        result = accept_transfer(self.store, "A", "X", dict(self.body, units=11))
        self.assertEqual(result, (409, {"error": "insufficient_stock"}))
        self.assertEqual(self.store.balance("A", "from", "pad"), 10)
