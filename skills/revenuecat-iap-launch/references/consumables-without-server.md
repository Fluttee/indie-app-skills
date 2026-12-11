# Consumables in an app with no server

For an app with no backend and no account (an offline game selling packs of
boosters, hints or coins) where the balance lives only on the device.
Checked with purchases_flutter 12.1.0 on 2026-12-11.

## Options

| Option | Fits when | Problem |
|---|---|---|
| RevenueCat webhook or REST sync to your server | The app has a server | Needs a server |
| RevenueCat Virtual Currencies | The balance can live on RevenueCat | Spending needs the secret REST key, so a server again |
| The app reads `CustomerInfo.nonSubscriptionTransactions` | No server | Everything below |

## The ledger the app keeps

Save one record next to the balance (in a store that "Reset settings" does
not clear):

- `since`: `CustomerInfo.requestDate` of the first answer on this install
  (RevenueCat server time, comparable to a transaction's `purchaseDate`).
  Every transaction already there is marked handed out.
- `ids`: the transaction ids handed out.
- `waits`: one product id per Buy started on this install and not handed out
  yet. Saved **before** `Purchases.purchase`.

A transaction is owed when its product is a pack, its id is not in `ids`,
its `purchaseDate` is not before `since`, and a wait for that product is
left (at most as many per product as waits). Hand it out, then add its id
and drop one wait, in one saved record.

Why the waits: a restore, or a purchase on a second device with the same
store account, can move the other device's transactions into this customer
(RevenueCat's transfer behavior). Without the waits, device B credits every
pack bought on device A once more. Without `since`, a reinstall plus Restore
credits every old pack again.

## Flow

1. Configure, then on each customer info (listener, purchase result,
   restore result) queue a delivery pass. Run all ledger reads and writes
   through one queue, so two updates never hand out the same transaction.
2. Buy: make sure the ledger exists (no answer yet, for example offline at
   start: fetch customer info, else return a network error), save a wait,
   purchase, run the queue, then report "added" only if the wait is gone.
   Otherwise say "paid, coming shortly".
3. Drop the wait on cancelled, not allowed and product not available. Keep it
   on pending, network and unknown errors: they may still be paid.
4. A delivery that throws is not marked, and runs again on the next
   customer info (next start at the latest).
5. Give the balance store a change stream: an open game screen adds the
   pack to the counts it shows and saves them again, so a save of its older
   counts cannot land last. On close, wait for its saves before dropping the
   listener.

## RevenueCat setup

- Test Store: New product, type **Consumable**, price per product. The price
  field is a number input; check its value before Create.
- An offering of its own (for example `boosters`), not the current one, with
  one Custom package per pack. Load it with `Offerings.getOffering(id)`.
- The product id says what the pack gives; keep that map in app code.

## Accepted limits

- Uninstall without a device backup loses the balance, and a purchase still
  pending at uninstall is never handed out. Keep packs small and cheap.
- A kill between hand-out and saving the ledger hands it out twice at the
  next start (in the player's favor).

## Verified

- Android Test Store, purchases_flutter 12.1.0 (2026-12-11): a consumable
  bought in the Test Store sheet shows up in
  `nonSubscriptionTransactions` of the purchase result, so it is handed out
  before Buy answers. After a force stop and relaunch the startup customer
  info lists it again, and the ledger hands it out no second time.

## Not verified yet

- Whether `transactionIdentifier` in `nonSubscriptionTransactions` is
  identical to the one in the purchase result's `storeTransaction` (the
  ledger does not depend on it).
- A real transfer between two devices on store sandbox accounts.
- A Google Play pending payment that completes after the app closed.
