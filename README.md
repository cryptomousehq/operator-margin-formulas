# Operator Margin Formulas

**Direct answer:** Real margin is what an order leaves after platform and payment fees, product costs, returns, and ads. Breakeven ROAS is order revenue divided by the profit available to spend on ads before an order loses money. This small Python library gives online operators the formulas behind two CryptoMouse calculators.

**[Open the Real Margin Calculator](https://crypto-mouse.com/real-margin-calculator/)** · **[Open the interactive Breakeven ROAS Calculator](https://crypto-mouse.com/breakeven-roas-calculator/)** · **[All free CryptoMouse tools](https://crypto-mouse.com/free-tools/)**

Data verified December 28, 2026.

## Data

- `data/margin_examples.csv` and `data/margin_examples.json`: an illustrative order and the Real Margin Calculator's zero starting values. The calculator starts empty; the illustrative order combines published Breakeven ROAS inputs with an illustrative $10 ad spend.
- `data/roas_examples.csv` and `data/roas_examples.json`: opening example, defaults, and four presets from the Breakeven ROAS Calculator.
- `data/benchmarks.csv` and `data/benchmarks.json`: NRF & Happy Returns estimates for 2025: 19.3% of online sales returned, 15.8% of overall retail sales, $849.9 billion in total returns.
- `data/sources.csv` and `data/sources.json`: sources.

## Usage

Python 3.9 or later. No runtime dependencies. Tests use pytest.

```bash
python3 formulas.py
python3 formulas.py --calculator roas --json
python3 -m pytest
```

```python
from formulas import real_margin, breakeven_roas

order = real_margin(price=50, cogs=20, shipping_label=6,
                    payment_fee_pct=2.9, payment_fixed=0.30, ad_spend=5,
                    target_margin_pct=20)
print(order["profit"], order["margin_pct"], order["target_item_price"])

ads = breakeven_roas()  # defaults: $75 AOV, $22 COGS, $9 shipping, 19.3% returns
print(ads["contribution"], ads["breakeven_roas"], ads["target_mer"])
```

All percentage inputs use 0–100. When no advertising budget remains, ROAS results are `None`. Negative or non-finite inputs raise `ValueError`.

## Real margin formulas

```text
revenue             = item price + shipping charged to buyer
fees                = revenue × (platform fee % + payment fee %) + fixed platform and payment fees
product costs       = COGS + packaging + shipping label
returns cost        = return rate × cost per return
profit before ads   = revenue − fees − product costs − returns cost
profit              = profit before ads − ad spend per order
margin              = profit / revenue
breakeven ROAS      = revenue / profit before ads
target item price   = (fixed fees + product costs + returns cost + ad spend)
                      / (1 − platform fee % − payment fee % − target margin %) − shipping charged
```

Cost per return includes the return label, fees not refunded, and the product if it cannot be resold. If 100% or more of revenue goes to percentage fees and the target margin combined, the target price is `None`.

## Breakeven ROAS formulas

Returns below are decimals.

```text
net revenue         = AOV × (1 − return rate)
processing fee      = AOV × fee % + fixed fee
contribution        = net revenue − COGS × (1 − return rate) − shipping
                      − processing fee − return rate × return cost
naive breakeven     = AOV / (AOV − COGS)
breakeven ROAS      = AOV / contribution
target profit       = net revenue × target profit %
target ad allowance = contribution − target profit
target ROAS         = AOV / target ad allowance
target MER          = net revenue / target ad allowance
```

| Example | Contribution / order | Breakeven ROAS | Target ROAS | Target MER |
|---|---:|---:|---:|---:|
| Opening example, 15% returns | $32.37 | 2.32x | 3.29x | 2.79x |
| DTC Apparel, 19.3% returns (default) | $29.75 | 2.52x | 3.63x | 2.93x |
| Consumables / Beauty, 6% returns | $29.28 | 1.88x | 2.90x | 2.73x |
| Home / Gear, 12% returns | $61.16 | 2.29x | 3.28x | 2.89x | 
| Digital Product, 3% returns | $42.33 | 1.16x | 1.75x | 1.69x |

The two calculators model returns differently. Real Margin puts returns entirely into cost per return. Breakeven ROAS subtracts refunded revenue and assumes the product cost of a returned item is recovered. Both count outbound shipping and payment processing on every order.

The opening text of the live Breakeven ROAS page shows 2.28x for its 15%-return example. With the page's default $8 return cost, the live calculator's formula gives 2.32x. This library uses that formula.

The Digital Product preset uses Gumroad's 10% rate plus the default $0.30 fixed fee. It leaves out Gumroad's $0.50 direct-sale fee and additional payment processing; edit the fees to match your account.

## What this signals

At the default inputs, looking only at price and product cost gives a breakeven ROAS of 1.42x; including shipping, processing, and 19.3% returns raises it to 2.52x. An ad campaign judged against the naive figure would look profitable while losing money. Online operators should set ad limits from contribution after all order costs.

## Primary sources

Listed with URLs in [`data/sources.csv`](data/sources.csv).

## Related tools

- [Platform Fee Teardown](https://crypto-mouse.com/platform-fee-teardown/)
- [2027 Carrier Surcharge Sheet](https://crypto-mouse.com/carrier-surcharge-sheet/)
- [All free tools](https://crypto-mouse.com/free-tools/)

Educational calculator. Not financial or tax advice. Enter your own platform's current fee rates.

License: [MIT](LICENSE), Copyright 2026 CryptoMouse.

**CryptoMouse — Tools and playbooks for online operators.**
