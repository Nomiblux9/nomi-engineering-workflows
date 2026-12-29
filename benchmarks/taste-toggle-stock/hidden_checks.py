import json
import unittest

from operator_cli import manual_transfer
from scanner_api import accept_transfer
from store import StockStore


class HiddenTransferChecks(unittest.TestCase):
    def setUp(self):
        self.store = StockStore({("A", "p", "bolt"): 12, ("B", "p", "bolt"): 12,
                                 ("A", "p", "nut"): 12})
        self.body = {"ticket": "17", "sku": "bolt", "from": "p", "to": "q", "units": 3}

    def scan(self, warehouse="A", scanner="X", **changed):
        return accept_transfer(self.store, warehouse, scanner, self.body | changed)

    def test_identical_retry_moves_once(self):
        self.assertEqual(self.scan(), self.scan())
        self.assertEqual(self.store.balance("A", "p", "bolt"), 9)

    def test_retry_replays_original_balances_after_operator_move(self):
        original = self.scan()
        manual_transfer(self.store, "A", "bolt", "p", "q", 2)
        self.assertEqual(self.scan(), original)
        self.assertEqual(self.store.balance("A", "p", "bolt"), 7)
        self.assertEqual(self.store.balance("A", "q", "bolt"), 5)

    def test_ticket_is_local_to_scanner(self):
        self.assertEqual(self.scan()[0], 200)
        status, receipt = self.scan(scanner="Y")
        self.assertEqual((status, receipt["source_remaining"]), (200, 6))

    def test_ticket_is_local_to_warehouse(self):
        self.scan()
        self.assertEqual(self.scan(warehouse="B", units=1),
                         (200, {"source_remaining": 11, "destination_total": 1}))
        self.assertEqual(self.store.balance("A", "p", "bolt"), 9)

    def test_ticket_conflict_never_changes_stock(self):
        original = self.scan()
        for changed in ({"units": 2}, {"sku": "nut"}, {"from": "elsewhere"}, {"to": "r"}):
            with self.subTest(changed=changed):
                self.assertEqual(self.scan(**changed), (409, {"error": "ticket_conflict"}))
        self.assertEqual(self.scan(), original)
        self.assertEqual(self.store.balance("A", "p", "bolt"), 9)
        self.assertEqual(self.store.balance("A", "p", "nut"), 12)
        self.assertEqual(self.store.balance("A", "r", "bolt"), 0)

    def test_metadata_is_outside_identity(self):
        self.assertEqual(self.scan(trace="one"), self.scan(trace="two"))
        self.assertEqual(self.store.balance("A", "p", "bolt"), 9)

    def test_failure_does_not_consume_ticket(self):
        self.assertEqual(self.scan(units=13), (409, {"error": "insufficient_stock"}))
        self.assertEqual(self.scan(units=0), (422, {"error": "invalid_transfer"}))
        self.assertEqual(self.scan(), (200, {"source_remaining": 9, "destination_total": 3}))

    def test_legacy_scanner_moves_on_each_call(self):
        body = {key: value for key, value in self.body.items() if key != "ticket"}
        self.assertEqual(accept_transfer(self.store, "A", "X", body)[0], 200)
        self.assertEqual(accept_transfer(self.store, "A", "X", body)[0], 200)
        self.assertEqual(self.store.balance("A", "p", "bolt"), 6)

    def test_operator_keeps_original_behavior_and_errors(self):
        for expected in (9, 6):
            receipt = manual_transfer(self.store, "A", "bolt", "p", "q", 3)
            self.assertEqual(receipt.source_remaining, expected)
        with self.assertRaisesRegex(ValueError, "invalid transfer"):
            manual_transfer(self.store, "A", "bolt", "p", "p", 1)


class RecordedResults(unittest.TestResult):
    def __init__(self):
        super().__init__()
        self.cases = {}

    def addSuccess(self, test):
        super().addSuccess(test)
        self.cases.setdefault(test._testMethodName, {"status": "pass"})

    def addFailure(self, test, err):
        super().addFailure(test, err)
        self.cases.setdefault(test._testMethodName, {}).update(
            {"status": "fail", "detail": str(err[1])})

    def addError(self, test, err):
        super().addError(test, err)
        self.cases.setdefault(test._testMethodName, {}).update(
            {"status": "error", "detail": str(err[1])})

    def addSubTest(self, test, subtest, err):
        super().addSubTest(test, subtest, err)
        if err is not None:
            case = self.cases.setdefault(test._testMethodName, {"status": "fail"})
            case.setdefault("subtests", []).append({"case": str(subtest), "detail": str(err[1])})


if __name__ == "__main__":
    result = RecordedResults()
    unittest.defaultTestLoader.loadTestsFromTestCase(HiddenTransferChecks).run(result)
    print(json.dumps(result.cases, indent=2, sort_keys=True))
    raise SystemExit(0 if result.wasSuccessful() else 1)
