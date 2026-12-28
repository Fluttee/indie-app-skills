---
name: woocommerce-backorder-stock
description: Show WooCommerce backorder products the way the website does in a custom storefront or mobile app. Covers how the stock fields differ between REST API v2 and v3 (v2 in_stock is true for backorder items and has no stock_status), the label order the website uses, and the places that break once a backorder item stops counting as in stock. Use when an app shows "In Stock" but the website shows "On backorder", when a list and a product page disagree, or when building a client that reads wc/v2 or wc/v3 products.
---

# WooCommerce backorder stock

Checked 2026-12-28 against the WooCommerce trunk source, and with unit tests on both payload shapes in a Flutter client. Not checked on a live store.

## Activation triggers

- The app shows "In Stock", the website shows "On backorder".
- The product list (v3) and the product page (v2) show different stock labels.

## What the API returns

| Field | v2 | v3 |
|---|---|---|
| `in_stock` | Yes. Means "not out of stock", so it is `true` on backorder | No |
| `stock_status` | No | `instock`, `outofstock`, `onbackorder` |
| `backordered` | Yes | Yes |
| `backorders_allowed` | Yes | Yes |

- `backorders_allowed` is a setting, not a state: a product with 18 left and backorders allowed is still in stock.
- With stock management off, the status "On backorder" gives `backorders_allowed: false` and `backordered: true`. Reading only `backorders_allowed` misses it.
- Data built by a plugin from `is_in_stock()` has the same trap as v2.

## The rule

Item is on backorder when `backordered == true` or `stock_status == 'onbackorder'`. Check it before in stock, as the website does: out of stock, then backorder, then in stock.

If the client stores two flags, set `inStock = false` and `backordersAllowed = true`. "Can buy" is then `inStock || backordersAllowed`, never `inStock` alone.

## What breaks after the change

Search every read of the in stock flag. These used to work only because v2 said `true`:

1. A saved cart: store the backorder flag with the variation, or checkout is blocked after a restart.
2. The quantity box in the cart.
3. The default variation: skipping items not in stock leaves nothing selected when all are on backorder.
4. "Hide out of stock" filters, vendor lists, bundle pickers, booking buttons, sale progress bars.
5. Edit screens for sellers: saving `inStock ? 'instock' : 'outofstock'` turns a backorder product into out of stock. Send the original status back.

## Check

Test both payload shapes for: status "On backorder" with stock not managed, 0 left with backorders allowed, some left with backorders allowed (must stay in stock), and out of stock.
