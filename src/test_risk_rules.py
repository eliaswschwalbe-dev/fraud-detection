from risk_rules import label_risk, score_transaction


def test_label_risk_thresholds():
    assert label_risk(10) == "low"
    assert label_risk(35) == "medium"
    assert label_risk(75) == "high"


def test_label_risk_boundaries():
    assert label_risk(29) == "low"
    assert label_risk(30) == "medium"
    assert label_risk(49) == "medium"
    assert label_risk(50) == "high"
    assert label_risk(100) == "high"


def test_large_amount_adds_risk():
    tx = {
        "device_risk_score": 10,
        "is_international": 0,
        "amount_usd": 1200,
        "velocity_24h": 1,
        "failed_logins_24h": 0,
        "prior_chargebacks": 0,
    }
    assert score_transaction(tx) >= 25


def _base_tx(**overrides):
    tx = {
        "device_risk_score": 10,
        "is_international": 0,
        "amount_usd": 50,
        "velocity_24h": 1,
        "failed_logins_24h": 0,
        "prior_chargebacks": 0,
    }
    tx.update(overrides)
    return tx


def test_high_risk_device_increases_score():
    assert score_transaction(_base_tx(device_risk_score=80)) > score_transaction(_base_tx())


def test_medium_risk_device_increases_score():
    assert score_transaction(_base_tx(device_risk_score=50)) > score_transaction(_base_tx())


def test_international_increases_score():
    assert score_transaction(_base_tx(is_international=1)) > score_transaction(_base_tx())


def test_high_velocity_increases_score_more_than_moderate():
    base = score_transaction(_base_tx())
    moderate = score_transaction(_base_tx(velocity_24h=4))
    high = score_transaction(_base_tx(velocity_24h=8))
    assert base < moderate < high


def test_prior_chargebacks_increase_score():
    base = score_transaction(_base_tx())
    one = score_transaction(_base_tx(prior_chargebacks=1))
    many = score_transaction(_base_tx(prior_chargebacks=3))
    assert base < one < many


def test_known_fraud_profile_scores_high():
    # Mirrors transaction 50011: risky device, international, burst activity, many failed logins.
    tx = _base_tx(
        device_risk_score=85,
        is_international=1,
        amount_usd=1400,
        velocity_24h=8,
        failed_logins_24h=7,
        prior_chargebacks=1,
    )
    assert label_risk(score_transaction(tx)) == "high"


def test_low_risk_profile_stays_low():
    assert label_risk(score_transaction(_base_tx())) == "low"


def test_score_is_capped_between_0_and_100():
    worst = _base_tx(
        device_risk_score=99, is_international=1, amount_usd=5000,
        velocity_24h=20, failed_logins_24h=20, prior_chargebacks=5,
    )
    assert score_transaction(worst) == 100
    assert score_transaction(_base_tx()) == 0


def _delta(field, below, at):
    """Points added when `field` moves from just below a threshold to exactly at it."""
    return score_transaction(_base_tx(**{field: at})) - score_transaction(_base_tx(**{field: below}))


def test_device_risk_boundaries():
    assert _delta("device_risk_score", 39, 40) == 10
    assert _delta("device_risk_score", 69, 70) == 15  # 10 -> 25


def test_amount_boundaries():
    assert _delta("amount_usd", 499.99, 500) == 10
    assert _delta("amount_usd", 999.99, 1000) == 15  # 10 -> 25


def test_velocity_boundaries():
    assert _delta("velocity_24h", 2, 3) == 5
    assert _delta("velocity_24h", 5, 6) == 15  # 5 -> 20


def test_failed_login_boundaries():
    assert _delta("failed_logins_24h", 1, 2) == 10
    assert _delta("failed_logins_24h", 4, 5) == 10  # 10 -> 20


def test_prior_chargeback_boundaries():
    assert _delta("prior_chargebacks", 0, 1) == 5
    assert _delta("prior_chargebacks", 1, 2) == 15  # 5 -> 20


def test_unknown_account_adds_risk():
    assert score_transaction(_base_tx(account_found=0)) == score_transaction(_base_tx()) + 10
    assert score_transaction(_base_tx(account_found=1)) == score_transaction(_base_tx())


def test_transaction_50008_profile_is_now_high():
    # Previously scored 50 and sat in "medium"; it was a $620 chargeback.
    tx = _base_tx(
        device_risk_score=68, is_international=1, amount_usd=620,
        velocity_24h=5, failed_logins_24h=3, prior_chargebacks=0,
    )
    assert score_transaction(tx) == 50
    assert label_risk(50) == "high"
