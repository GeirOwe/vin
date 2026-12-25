# Vindetalj

A person opens one wine from the collection and sees its drinking window, rating, stock, food pairing, grapes, Vinmonopolet lookup, details, and delete action.

## Sub-features

- `detail-open` opens a wine from Samling.
- `detail-sections` shows the wine page sections in order.
- `detail-stock` changes quantity with `-`, `+`, and `Lagre`.

## How to get to it (user POV)

- From Samling, choose `Åpne` on a wine.
- Open `$UI_BASE/wines/{id}` while signed in.

## Driving it with the browser

Preconditions:

- `vin-verify doctor` is ok.
- `vin-verify seed` has created `Barolo Riserva` with quantity 1.
- The browser is signed in as `vin-verify`.

- **Open the wine.** Go to `$UI_BASE/samling` and choose `Åpne Barolo Riserva`. The heading is `Barolo Riserva`. The back link is `← Tilbake til samlingen`.
- **See the sections.** The headings appear in this order: `Drikkevindu`, `Vurdering`, `Beholdning`, `Passer til`, `Druer`, `Vinmonopolet`, `Om`, `Slett vin`. Seeded Barolo shows `Ingen vurdering ennå`, `Ingen matparing lagret.`, and `Ingen druer registrert`.
- **Change stock.** Under `Beholdning`, choose `+`. The pending quantity becomes 2. Choose `Lagre`. The shown quantity stays 2. Choose `-` and `Lagre` to put it back to 1 if a later journey still needs the seeded quantity.
- **Proof.** Save a snapshot and a screenshot of the opened wine to `$EVIDENCE_DIR/vin-detalj/`.

## Gotchas

- `Lagre` under `Beholdning` stays disabled until the pending quantity differs from the stored quantity.
- Refreshing from Vinmonopolet and deleting the wine are separate journeys. This file only opens the page and checks stock.
- A successful Vinmonopolet fetch hides the hero heading while `Om` is open for edit.
