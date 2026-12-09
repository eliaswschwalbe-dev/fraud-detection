import pandas as pd

from analyze_fraud import summarize_results


def _scored():
    return pd.DataFrame(
        {
            "transaction_id": [1, 2, 3, 4, 5],
            "amount_usd": [1000.0, 200.0, 500.0, 50.0, 25.0],
            "risk_label": ["high", "high", "medium", "low", "low"],
        }
    )


def _chargebacks():
    # Tx 1 (high) and tx 4 (low, i.e. missed fraud) are chargebacks.
    return pd.DataFrame(
        {"transaction_id": [1, 4], "loss_amount_usd": [900.0, 50.0]}
    )


def _row(summary, label):
    return summary.set_index("risk_label").loc[label]


def test_fraud_loss_dollars_by_label():
    summary = summarize_results(_scored(), _chargebacks())
    assert _row(summary, "high")["fraud_loss_usd"] == 900.0
    assert _row(summary, "medium")["fraud_loss_usd"] == 0
    assert _row(summary, "low")["fraud_loss_usd"] == 50.0  # fraud we missed
    assert summary["fraud_loss_usd"].sum() == 950.0


def test_false_positives_only_count_flagged_legit_transactions():
    summary = summarize_results(_scored(), _chargebacks())
    assert _row(summary, "high")["false_positives"] == 1    # tx 2
    assert _row(summary, "medium")["false_positives"] == 1  # tx 3
    assert _row(summary, "low")["false_positives"] == 0     # never a false positive


def test_existing_columns_unchanged():
    summary = summarize_results(_scored(), _chargebacks())
    assert _row(summary, "high")["transactions"] == 2
    assert _row(summary, "high")["chargebacks"] == 1
    assert _row(summary, "high")["chargeback_rate"] == 0.5
    assert len(summary) == 3


def test_no_chargebacks_gives_zero_loss():
    empty = pd.DataFrame({"transaction_id": [], "loss_amount_usd": []})
    summary = summarize_results(_scored(), empty)
    assert (summary["fraud_loss_usd"] == 0).all()
    assert summary["false_positives"].sum() == 3  # every flagged tx is legit
