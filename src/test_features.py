import pandas as pd

from features import build_model_frame
from risk_rules import label_risk, score_transaction


def _accounts():
    return pd.DataFrame({"account_id": [1], "prior_chargebacks": [0]})


def _transactions(account_ids):
    n = len(account_ids)
    return pd.DataFrame(
        {
            "transaction_id": range(n),
            "account_id": account_ids,
            "amount_usd": [50.0] * n,
            "device_risk_score": [10] * n,
            "is_international": [0] * n,
            "velocity_24h": [1] * n,
            "failed_logins_24h": [0] * n,
        }
    )


def test_known_account_is_marked_found():
    frame = build_model_frame(_transactions([1]), _accounts())
    assert frame["account_found"].tolist() == [1]
    assert len(frame) == 1


def test_unknown_account_is_marked_and_scored_above_known():
    frame = build_model_frame(_transactions([1, 999]), _accounts())
    assert frame["account_found"].tolist() == [1, 0]
    assert frame["prior_chargebacks"].notna().all()
    known, unknown = (score_transaction(r.to_dict()) for _, r in frame.iterrows())
    assert unknown > known
    assert label_risk(known) == "low"
