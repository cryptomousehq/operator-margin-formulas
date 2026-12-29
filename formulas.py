#!/usr/bin/env python3
"""Real margin and breakeven ROAS formulas. Standard library only.

All percentage inputs use 0-100. Monetary inputs are USD.
https://crypto-mouse.com/real-margin-calculator/
https://crypto-mouse.com/breakeven-roas-calculator/
"""
import argparse
import json
import math
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"


def _check(**values):
    out = {}
    for name, value in values.items():
        try:
            n = float(value)
        except (TypeError, ValueError):
            raise ValueError(f"{name} must be a number.") from None
        if not math.isfinite(n) or n < 0:
            raise ValueError(f"{name} must be a finite non-negative number.")
        out[name] = n
    return out


def _ratio(numerator, denominator):
    return numerator / denominator if denominator > 0 else None


def gross_margin(price, cogs):
    """Margin after product cost only, as a percentage."""
    v = _check(price=price, cogs=cogs)
    if v["price"] == 0:
        raise ValueError("price must be greater than zero.")
    return (v["price"] - v["cogs"]) / v["price"] * 100


def real_margin(price, shipping_charged=0, cogs=0, packaging=0, shipping_label=0,
                platform_fee_pct=0, platform_fixed=0, payment_fee_pct=0, payment_fixed=0,
                ad_spend=0, return_rate_pct=0, return_cost=0, target_margin_pct=0):
    """Per-order profit. Returns are modeled only as return rate multiplied by cost per return."""
    v = _check(price=price, shipping_charged=shipping_charged, cogs=cogs, packaging=packaging,
               shipping_label=shipping_label, platform_fee_pct=platform_fee_pct,
               platform_fixed=platform_fixed, payment_fee_pct=payment_fee_pct,
               payment_fixed=payment_fixed, ad_spend=ad_spend, return_rate_pct=return_rate_pct,
               return_cost=return_cost, target_margin_pct=target_margin_pct)
    if v["return_rate_pct"] > 100:
        raise ValueError("return_rate_pct cannot exceed 100.")
    revenue = v["price"] + v["shipping_charged"]
    fee_rate = (v["platform_fee_pct"] + v["payment_fee_pct"]) / 100
    fixed_fees = v["platform_fixed"] + v["payment_fixed"]
    fees = revenue * fee_rate + fixed_fees
    product_costs = v["cogs"] + v["packaging"] + v["shipping_label"]
    returns = v["return_rate_pct"] / 100 * v["return_cost"]
    before_ads = revenue - fees - product_costs - returns
    profit = before_ads - v["ad_spend"]
    denominator = 1 - fee_rate - v["target_margin_pct"] / 100
    target_price = None
    if denominator > 0:
        target_price = (fixed_fees + product_costs + returns + v["ad_spend"]) / denominator - v["shipping_charged"]
    return {
        "revenue": revenue,
        "fees": fees,
        "product_costs": product_costs,
        "returns_cost": returns,
        "ad_spend": v["ad_spend"],
        "profit": profit,
        "margin_pct": profit / revenue * 100 if revenue else None,
        "profit_before_ads": before_ads,
        "breakeven_roas": _ratio(revenue, before_ads),
        "target_item_price": target_price,
    }


def breakeven_roas(aov=75, cogs=22, shipping=9, return_rate_pct=19.3, return_cost=8,
                   fee_pct=2.9, fixed_fee=0.30, target_profit_pct=15):
    """Contribution and ROAS after refunds. Returned product cost is assumed recovered."""
    v = _check(aov=aov, cogs=cogs, shipping=shipping, return_rate_pct=return_rate_pct,
               return_cost=return_cost, fee_pct=fee_pct, fixed_fee=fixed_fee,
               target_profit_pct=target_profit_pct)
    if v["aov"] <= 0:
        raise ValueError("aov must be greater than zero.")
    if v["return_rate_pct"] > 100:
        raise ValueError("return_rate_pct cannot exceed 100.")
    a = v["aov"]
    ret = v["return_rate_pct"] / 100
    keep = 1 - ret
    net_revenue = a * keep
    processing = a * v["fee_pct"] / 100 + v["fixed_fee"]
    contribution = (net_revenue - v["cogs"] * keep - v["shipping"] - processing
                    - ret * v["return_cost"])
    target_profit = net_revenue * v["target_profit_pct"] / 100
    allowance = contribution - target_profit
    return {
        "net_revenue": net_revenue,
        "processing_fee": processing,
        "naive_breakeven_roas": _ratio(a, a - v["cogs"]),
        "contribution": contribution,
        "contribution_pct": contribution / a * 100,
        "breakeven_roas": _ratio(a, contribution),
        "max_breakeven_cpa": max(0.0, contribution),
        "target_profit": target_profit,
        "max_target_cpa": allowance if allowance > 0 else None,
        "target_roas": _ratio(a, allowance),
        "target_mer": _ratio(net_revenue, allowance),
    }


def return_scenarios(**inputs):
    """Compare 0%, 8%, the chosen rate, and 25% returns."""
    inputs = dict(inputs)
    chosen = inputs.pop("return_rate_pct", 19.3)
    return [
        {"return_rate_pct": rate, **breakeven_roas(return_rate_pct=rate, **inputs)}
        for rate in (0, 8, chosen, 25)
    ]


def roas(conversion_value, ad_spend):
    """Reported purchase ROAS: conversion value divided by ad spend."""
    v = _check(conversion_value=conversion_value, ad_spend=ad_spend)
    if v["ad_spend"] == 0:
        raise ValueError("ad_spend must be greater than zero.")
    return v["conversion_value"] / v["ad_spend"]


def marketing_efficiency_ratio(net_revenue, total_ad_spend):
    """Net revenue divided by total ad spend."""
    v = _check(net_revenue=net_revenue, total_ad_spend=total_ad_spend)
    if v["total_ad_spend"] == 0:
        raise ValueError("total_ad_spend must be greater than zero.")
    return v["net_revenue"] / v["total_ad_spend"]


def load_examples(name):
    with (DATA / f"{name}.json").open(encoding="utf-8") as f:
        return json.load(f)[name]


def example_inputs(row):
    return {k: v for k, v in row.items() if k not in ("id", "label", "notes", "source_url")}


def main(argv=None):
    p = argparse.ArgumentParser(description="Run saved example calculations.")
    p.add_argument("--calculator", choices=["margin", "roas", "all"], default="all")
    p.add_argument("--json", action="store_true", help="Print JSON")
    a = p.parse_args(argv)
    output = {}
    if a.calculator in ("margin", "all"):
        output["real_margin"] = {r["id"]: real_margin(**example_inputs(r)) for r in load_examples("margin_examples")}
    if a.calculator in ("roas", "all"):
        output["breakeven_roas"] = {r["id"]: breakeven_roas(**example_inputs(r)) for r in load_examples("roas_examples")}
    if a.json:
        print(json.dumps(output, indent=2))
        return

    def show(value, kind):
        if value is None:
            return "n/a"
        if kind == "x":
            return f"{value:.2f}x"
        if kind == "%":
            return f"{value:.1f}%"
        return ("-$" if value < 0 else "$") + f"{abs(value):.2f}"

    for group, results in output.items():
        print(group)
        for key, r in results.items():
            if group == "real_margin":
                print(f"  {key}: profit {show(r['profit'], '$')}, margin {show(r['margin_pct'], '%')}, "
                      f"breakeven ROAS {show(r['breakeven_roas'], 'x')}, "
                      f"target item price {show(r['target_item_price'], '$')}")
            else:
                print(f"  {key}: contribution {show(r['contribution'], '$')}, "
                      f"breakeven ROAS {show(r['breakeven_roas'], 'x')}, "
                      f"target ROAS {show(r['target_roas'], 'x')}, target MER {show(r['target_mer'], 'x')}")


if __name__ == "__main__":
    main()
