---
name: woocommerce-stripe-app-payments
description: Complete a WooCommerce order that was paid with Stripe in a mobile app. Covers why the order stays pending, confirming the payment intent on the server instead of trusting the app, the checks to make, what the official WooCommerce Stripe plugin stores and what its webhook accepts, manual capture, and the holes to avoid (order key in metadata, path injection in the intent ID). Use when "paid in the app but the order is still pending", when adding a payment confirmation endpoint to a WordPress plugin, or when the Stripe webhook ignores orders from an app.
---

# Stripe payments from an app on WooCommerce

Read in the source of WooCommerce Stripe Gateway 11.3.0 on 2026-12-28. The endpoint below passed unit tests with a fake Stripe. On 2026-12-28 it also completed a real test card payment (iOS, Stripe test mode) on a WooCommerce store, and refused the same payment for another order. Manual capture, Apple Pay and Google Pay: **not verified**.

## Why the order stays pending

- The app must not set the order to `processing` itself. A server that allows it lets any buyer mark an unpaid order as paid, so a correct server refuses it.
- The webhook of the official plugin takes a payment intent only when the order already has it in the meta `_stripe_intent_id`, or, if that is empty, when the intent has a valid `metadata.order_key`. `metadata.order_id` alone is not enough.
- An app that only logs the refused update shows a success page for an order that is still pending. The customer may then pay a second time.

## Confirm on the server

The app sends the order ID, the order key and the payment intent ID. The server reads the intent from Stripe and checks, in this order:

1. The intent ID matches `^pi_\w+$` (with the `D` flag in PHP), and the order key is right.
2. The order is `processing` or `completed`: answer success, the webhook was faster. Do not use the paid date for this, a refunded order keeps it.
3. The order still waits for a payment.
4. `metadata.order_id` is this order. Without it, one payment can be used for many orders.
5. The intent is `succeeded`, or `requires_capture` for manual capture.
6. The charge is not refunded or disputed. The intent stays `succeeded` after a refund, so load it with `expand[]=latest_charge`.
7. Currency and amount are the ones of the order: `amount_received`, or `amount_capturable` for manual capture. Use the same function that computed the amount of the intent.

Then:

- Paid: `payment_complete($charge_id)`. The transaction ID of the official plugin is the charge (`ch_`), not the intent.
- Manual capture: save the charge as transaction ID and set `on-hold`.
- Save `_stripe_intent_id` and `_stripe_charge_captured` (`yes` or `no`). The plugin captures only when it is exactly `no`.

## Holes to avoid

- Put the order key in the intent metadata only if the caller already sent the right key. If anyone can get it added, a declined card on someone else's order makes the webhook mark that order as failed.
- Remove the order key from any route that returns the intent.
- `WP_REST_Request::get_params()` lets the query string replace a parameter matched in the URL, so the pattern of the route does not protect an ID used in a request to Stripe. Check the ID again.

## In the app

- After the payment succeeded, no error may lead to code that deletes the order or says the payment failed.
- Retry network errors and 5xx, never a 4xx.
- Keep the old behaviour only when the answer has the code `rest_no_route` (older plugin). Check that the HTTP client gives you the body of a 404 instead of throwing.
- The secret key on the website and the publishable key in the app must be of the same Stripe account. If not, the server gets "No such payment_intent".
