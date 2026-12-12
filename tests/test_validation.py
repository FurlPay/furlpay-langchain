"""Input-validation tests: money-moving tools must reject bad arguments
before anything reaches the API (or the demo simulator)."""

import os

os.environ.pop("FURLPAY_API_KEY", None)

import pytest
from pydantic import ValidationError

from furlpay_langchain import FurlPayClient, get_furlpay_tools

BY_NAME = {t.name: t for t in get_furlpay_tools()}


@pytest.mark.parametrize("tool,args", [
    ("furlpay_create_payment", {"amount": 0}),
    ("furlpay_create_payment", {"amount": -5}),
    ("furlpay_send_transfer", {"to": "someone", "amount": -1}),
    ("furlpay_place_investment_order", {"symbol": "VOO", "side": "buy", "notional": 0}),
    ("furlpay_get_swap_quote", {"from_token": "SOL", "to_token": "USDC", "amount": -2}),
    ("furlpay_set_agent_budget", {"agent_id": "a", "limit": 0}),
    ("furlpay_create_x402_paywall", {"resource": "/api/x", "price": -0.01}),
    ("furlpay_pay_for_resource", {"url": "https://example.com/x", "max_amount": 0}),
])
def test_non_positive_amounts_rejected(tool, args):
    with pytest.raises(ValidationError):
        BY_NAME[tool].invoke(args)


@pytest.mark.parametrize("tool,args", [
    ("furlpay_place_investment_order", {"symbol": "VOO", "side": "hold", "notional": 10}),
    ("furlpay_set_agent_budget", {"agent_id": "a", "limit": 10, "period": "yearly"}),
    ("furlpay_create_x402_paywall", {"resource": "/api/x", "price": 0.01, "network": "bitcoin"}),
])
def test_invalid_choices_rejected(tool, args):
    with pytest.raises(ValidationError):
        BY_NAME[tool].invoke(args)


def test_choices_are_case_insensitive():
    out = BY_NAME["furlpay_place_investment_order"].invoke(
        {"symbol": "voo", "side": "BUY", "notional": 10}
    )
    assert out["side"] == "buy"


def test_demo_swap_unknown_pair_raises_instead_of_fake_rate():
    client = FurlPayClient()
    with pytest.raises(ValueError, match="No demo rate"):
        client.swap_quote("DOGE", "USDC", 100)


def test_demo_swap_same_token_is_one_to_one():
    out = FurlPayClient().swap_quote("USDC", "usdc", 25)
    assert out["amount_out"] == 25


def test_client_rejects_non_positive_amounts_directly():
    client = FurlPayClient()
    with pytest.raises(ValueError):
        client.create_payment(-1)
    with pytest.raises(ValueError):
        client.send_transfer("someone", 0)
    with pytest.raises(ValueError):
        client.swap_quote("SOL", "USDC", -1)
