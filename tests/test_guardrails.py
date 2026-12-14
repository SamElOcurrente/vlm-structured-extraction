import json

from vlmx.guardrails import extract
from vlmx.schemas import Receipt, Table

GOOD = {
    "merchant": "Shop",
    "date": "2024-05-01",
    "currency": "EUR",
    "items": [{"description": "Coffee", "quantity": 2, "unit_price": 1.5, "amount": 3.0}],
    "tax": 0.3,
    "total": 3.3,
}


class FakeBackend:
    def __init__(self, answers):
        self.answers = list(answers)
        self.calls = []

    def complete(self, messages, json_schema):
        self.calls.append(messages)
        return self.answers.pop(0)


def test_valid_answer_passes_first_time():
    res = extract(FakeBackend([json.dumps(GOOD)]), "data:", "receipt", Receipt)
    assert res.status == "ok" and res.attempts == 1 and res.data["total"] == 3.3


def test_business_rule_triggers_repair_loop():
    bad = {**GOOD, "total": 99.0}
    backend = FakeBackend([json.dumps(bad), json.dumps(GOOD)])
    res = extract(backend, "data:", "receipt", Receipt)
    assert res.status == "ok" and res.attempts == 2
    feedback = backend.calls[1][-1]["content"]
    assert "does not match total" in feedback


def test_abstains_after_retries():
    backend = FakeBackend(['{"merchant": ""}'] * 3)
    res = extract(backend, "data:", "receipt", Receipt, max_retries=2)
    assert res.status == "needs_review" and res.attempts == 3 and res.errors


def test_table_rule():
    t = Table(header=["a", "b"], rows=[["1", "2"], ["3"]])
    assert t.rules() == ["row 1 has 1 cells, header has 2"]
