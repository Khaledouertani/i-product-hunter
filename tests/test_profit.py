import pytest

from product_hunter.analyze import analyze_row
from product_hunter.profit import Fees, compute_profit
from product_hunter.verdict import MISSING, REJECT_MARGIN, REJECT_RULE, TO_STUDY, TO_TEST

FEES = Fees(
    commission_pct=0.13,
    payment_pct=0.03,
    fixed_fee=0.30,
    returns_provision_pct=0.03,
    min_margin=0.20,
    min_net_profit=5.0,
)


def row(**overrides):
    base = {
        "name": "test",
        "buy_price": "9",
        "supplier_shipping": "3",
        "sell_price": "30",
        "sales_observed": "40",
        "competitors": "12",
        "risk": "Moyen",
        "supplier_type": "Grossiste",
    }
    base.update(overrides)
    return base


def test_profit_matches_spreadsheet_example():
    # Même exemple que la fiche tableur : 30 $ de vente -> 12 $ de bénéfice net, 40 % de marge.
    p = compute_profit(30, 9, 3, FEES)
    assert p.platform_fees == pytest.approx(5.10)
    assert p.returns_provision == pytest.approx(0.90)
    assert p.net_profit == pytest.approx(12.0)
    assert p.margin == pytest.approx(0.40)


def test_invalid_prices_raise():
    with pytest.raises(ValueError):
        compute_profit(0, 1, 1, FEES)
    with pytest.raises(ValueError):
        compute_profit(10, -1, 1, FEES)


def test_good_product_is_to_test():
    assert analyze_row(row(), FEES).verdict == TO_TEST


def test_high_risk_is_to_study():
    assert analyze_row(row(risk="Élevé"), FEES).verdict == TO_STUDY


def test_retailer_is_rejected_even_with_great_margin():
    assert analyze_row(row(supplier_type="Retailer"), FEES).verdict == REJECT_RULE


def test_missing_data():
    assert analyze_row(row(sales_observed=""), FEES).verdict == MISSING
    assert analyze_row(row(competitors=""), FEES).verdict == MISSING
    assert analyze_row(row(supplier_type="Inconnu"), FEES).verdict == MISSING
    assert analyze_row(row(sell_price=""), FEES).verdict == MISSING


def test_low_margin_is_rejected():
    assert analyze_row(row(buy_price="14", sell_price="20"), FEES).verdict == REJECT_MARGIN


def test_comma_decimal_is_accepted():
    r = analyze_row(row(buy_price="9,00", sell_price="30,00"), FEES)
    assert r.profit.net_profit == pytest.approx(12.0)


@pytest.mark.parametrize("risk", ["élevé", "ELEVE", " Élevé "])
def test_high_risk_spelling_variants(risk):
    assert analyze_row(row(risk=risk), FEES).verdict == TO_STUDY


@pytest.mark.parametrize("supplier", ["retailer", "RETAILER", " Retailer "])
def test_retailer_spelling_variants(supplier):
    assert analyze_row(row(supplier_type=supplier), FEES).verdict == REJECT_RULE


def test_empty_or_unknown_values_are_never_approved():
    assert analyze_row(row(risk=""), FEES).verdict == MISSING
    assert analyze_row(row(risk="xyz"), FEES).verdict == MISSING
    assert analyze_row(row(supplier_type="xyz"), FEES).verdict == MISSING
