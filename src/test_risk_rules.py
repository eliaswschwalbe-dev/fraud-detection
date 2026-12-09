from risk_rules import label_risk, score_transaction


def test_label_risk_thresholds():
    assert label_risk(10) == "low"
    assert label_risk(35) == "medium"
    assert label_risk(75) == "high"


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
