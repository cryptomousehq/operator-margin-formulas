import contextlib
import io
import json

import pytest

import formulas

INPUTS = dict(price=50, shipping_charged=10, cogs=20, packaging=2, shipping_label=6,
              platform_fee_pct=6.5, platform_fixed=.20, payment_fee_pct=3, payment_fixed=.25,
              ad_spend=5, return_rate_pct=10, return_cost=10, target_margin_pct=20)


def test_real_margin_breakdown():
    r = formulas.real_margin(**INPUTS)
    assert r["revenue"] == 60
    assert r["fees"] == pytest.approx(6.15)
    assert r["product_costs"] == 28
    assert r["returns_cost"] == 1
    assert r["profit_before_ads"] == pytest.approx(24.85)
    assert r["profit"] == pytest.approx(19.85)
    assert r["margin_pct"] == pytest.approx(19.85 / 60 * 100)
    assert r["breakeven_roas"] == pytest.approx(60 / 24.85)


def test_target_price_achieves_target_margin():
    r = formulas.real_margin(**INPUTS)
    changed = dict(INPUTS, price=r["target_item_price"])
    assert formulas.real_margin(**changed)["margin_pct"] == pytest.approx(20)


@pytest.mark.parametrize("target", [90.5, 95, 100])
def test_unreachable_target(target):
    assert formulas.real_margin(**dict(INPUTS, target_margin_pct=target))["target_item_price"] is None


def test_zero_order():
    r = formulas.real_margin(price=0)
    assert r["revenue"] == 0 and r["profit"] == 0
    assert r["margin_pct"] is None and r["breakeven_roas"] is None


def test_losing_margin():
    r = formulas.real_margin(price=10, cogs=12, ad_spend=2)
    assert r["profit"] == -4
    assert r["profit_before_ads"] == -2
    assert r["breakeven_roas"] is None


def test_gross_margin():
    assert formulas.gross_margin(50, 30) == pytest.approx(40)
    with pytest.raises(ValueError):
        formulas.gross_margin(0, 10)


def test_opening_roas_example():
    r = formulas.breakeven_roas(return_rate_pct=15)
    assert f"{r['naive_breakeven_roas']:.2f}" == "1.42"
    assert r["net_revenue"] == pytest.approx(63.75)
    assert r["processing_fee"] == pytest.approx(2.475)
    assert r["contribution"] == pytest.approx(32.375)
    assert f"{r['breakeven_roas']:.2f}" == "2.32"


def test_default_roas_and_targets():
    r = formulas.breakeven_roas()
    expected = 75 * .807 - 22 * .807 - 9 - 2.475 - 8 * .193
    assert r["contribution"] == pytest.approx(expected)
    assert r["max_breakeven_cpa"] == pytest.approx(expected)
    assert r["target_profit"] == pytest.approx(75 * .807 * .15)
    assert r["max_target_cpa"] == pytest.approx(expected - r["target_profit"])
    assert r["target_roas"] == pytest.approx(75 / r["max_target_cpa"])
    assert r["target_mer"] == pytest.approx(r["net_revenue"] / r["max_target_cpa"])


def test_no_returns_and_zero_target():
    r = formulas.breakeven_roas(return_rate_pct=0, target_profit_pct=0)
    assert r["contribution"] == pytest.approx(41.525)
    assert r["target_roas"] == pytest.approx(r["breakeven_roas"])
    assert r["target_mer"] == pytest.approx(r["breakeven_roas"])


def test_unprofitable_roas():
    r = formulas.breakeven_roas(cogs=100)
    assert r["contribution"] < 0
    assert r["breakeven_roas"] is None and r["naive_breakeven_roas"] is None
    assert r["max_breakeven_cpa"] == 0
    assert r["max_target_cpa"] is None and r["target_roas"] is None and r["target_mer"] is None


def test_profitable_but_target_too_high():
    r = formulas.breakeven_roas(target_profit_pct=70)
    assert r["breakeven_roas"] is not None
    assert r["target_roas"] is None


def test_return_scenarios():
    rows = formulas.return_scenarios(return_rate_pct=15, aov=100)
    assert [r["return_rate_pct"] for r in rows] == [0, 8, 15, 25]
    contributions = [r["contribution"] for r in rows]
    assert contributions == sorted(contributions, reverse=True)


def test_reported_metrics():
    assert formulas.roas(300, 100) == 3
    assert formulas.marketing_efficiency_ratio(240, 100) == pytest.approx(2.4)
    with pytest.raises(ValueError):
        formulas.roas(300, 0)
    with pytest.raises(ValueError):
        formulas.marketing_efficiency_ratio(240, 0)


@pytest.mark.parametrize("function,kwargs", [
    (formulas.real_margin, {"price": -1}),
    (formulas.real_margin, {"price": 10, "return_rate_pct": 101}),
    (formulas.real_margin, {"price": float("nan")}),
    (formulas.breakeven_roas, {"aov": 0}),
    (formulas.breakeven_roas, {"return_rate_pct": 101}),
    (formulas.breakeven_roas, {"shipping": -1}),
])
def test_invalid_inputs(function, kwargs):
    with pytest.raises(ValueError):
        function(**kwargs)


def test_saved_examples_run():
    roas = formulas.load_examples("roas_examples")
    assert len(roas) == 5
    for row in roas:
        assert formulas.breakeven_roas(**formulas.example_inputs(row))["net_revenue"] > 0
    default = next(r for r in roas if r["id"] == "dtc_apparel")
    assert formulas.breakeven_roas(**formulas.example_inputs(default)) == pytest.approx(formulas.breakeven_roas())
    margin = formulas.load_examples("margin_examples")[0]
    assert formulas.real_margin(**formulas.example_inputs(margin))["profit"] == pytest.approx(29.981)


def test_cli():
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        formulas.main(["--calculator", "roas", "--json"])
    data = json.loads(out.getvalue())
    assert list(data) == ["breakeven_roas"]
    with contextlib.redirect_stdout(io.StringIO()) as text:
        formulas.main([])
    assert "shopify_example" in text.getvalue()

import csv
import json

def test_data_files_match():
    sources = json.loads((formulas.DATA / "sources.json").read_text(encoding="utf-8"))["sources"]
    urls = {s["url"] for s in sources}
    assert urls and all(u.startswith("https://") for u in urls)
    for path in sorted(formulas.DATA.glob("*.json")):
        name = path.stem
        rows = json.loads(path.read_text(encoding="utf-8"))[name]
        with (formulas.DATA / f"{name}.csv").open(encoding="utf-8", newline="") as f:
            csv_rows = list(csv.DictReader(f))
        assert [{k: "" if v is None else str(v) for k, v in r.items()} for r in rows] == csv_rows
        for row in rows:
            for key in ("source_url", "additional_source_urls"):
                value = row.get(key)
                if value:
                    for u in value.split(" | "):
                        assert u in urls, (name, u)
