---
name: woocommerce-unpriced-products
description: Stop a custom storefront or mobile app from selling WooCommerce products or variations that have no price for $0. Covers what the REST API returns for them (purchasable false but still in stock, price as an empty string or 0), which cases must stay sellable (free products, external and grouped types, hidden and wholesale prices), and every place to gate. Use when an app shows "$0.00", when a variation can be added to the cart for 0, or when building a WooCommerce client that reads wc/v3 products.
---

# WooCommerce products without a price

Checked 2026-12-24 against `wc/v3` on a live WooCommerce demo store, in a Flutter client.

## Activation triggers

- A product page, card or cart row shows `$0.00`.
- A variation can be added to the cart for 0.

## What the API returns

- WooCommerce does not sell an item whose price is empty: `purchasable` is `false`.
- `stock_status` still says `instock`, so a client that only checks stock lets the user buy it.
- `price` is normally `""`. The store checked returned the number `0` for variations, so test for "empty or <= 0", not only for an empty string.
- One variable product can mix priced and unpriced variations. `purchasable` is per variation.

## The rule

An item is not for sale when `purchasable == false` and its price is empty or <= 0. Both parts matter:

| Case | Why it must stay out of the rule |
|---|---|
| Free product | Price 0 but `purchasable: true` |
| External, grouped | Never purchasable, but they have their own button. Limit the rule to simple, variable and subscription types |
| `purchasable` missing | Other platforms or old cached data: treat as unknown, not as false |
| Prices hidden from guests (B2B plugins) | The guest may still request a quote |
| Wholesale price in `meta_data` | Apply it before the check. The parent of a variable product may have no price while its variations do |

## Where to gate

1. Set the flag when parsing, and make the item count as out of stock with no backorder. Most buttons then follow.
2. Add to cart in the cart model itself, not only on the button.
3. Checkout: an item can already be in a saved cart.
4. Every read of the raw backorder flag, which skips the stock check.
5. Price text, sale badge and countdown: on the product page, cards, grouped rows and server-driven templates. When an unpriced variation is selected, hide the parent's price too, a price next to a locked button is misleading.

## Check

Pick a product with both kinds of variations and switch between them: the price must go away and come back, and tapping the locked buttons must leave the cart empty.
