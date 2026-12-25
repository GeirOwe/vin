# Legg til vin

A person adds a bottle from the form, and that bottle shows up in the collection.

## Sub-features

- `add-required` creates a wine from name, type, producer, and quantity.
- `add-appears` shows the new wine on Samling.
- `add-restock-empty` increases quantity when the same wine is already in Tomme.
- `add-restock-existing` increases quantity when the same wine is already in Samling.

## How to get to it (user POV)

- Choose `Legg inn` on the front page.
- Open `$UI_BASE/legg-til`.

## Driving it with the browser

Preconditions:

- `vin-verify doctor` is ok.
- The browser is signed in as `vin-verify`.
- Use a name that is not already seeded, such as `Verify Barolo`.

- **Open the form.** Choose `Legg inn` on `$UI_BASE/`. `Opprett vin` is at the top. `Antall` is `1` and sits on the same line, to the right of `Opprett vin`. There is no separate `Antall` section. `Pris` is below `Vindetaljer`.
- **Fill the bottle.** Fill `Navn` with `Verify Barolo`, `Type` with `Red`, and `Produsent` with `Gaja`. Leave `Antall` at `1`.
- **Save.** Choose `Opprett vin`. The text `Opprettet!` appears.
- **See it in the collection.** Choose `Samling`. A button named `Åpne Verify Barolo` is visible.
- **Add the same wine again.** Open `$UI_BASE/legg-til`, fill the same `Navn`, `Type`, and `Produsent`, leave `Antall` at `1`, and choose `Opprett vin`. The text `Antall økt!` appears. Samling still has one `Åpne Verify Barolo`, and its quantity is 2.
- **Restock from Tomme.** Open `Åpne Verify Barolo`, reduce quantity to 0 with `-` and `Lagre`. Open `$UI_BASE/legg-til` again, fill the same `Navn`, `Type`, and `Produsent`, leave `Antall` at `1`, and choose `Opprett vin`. The text `Antall økt!` appears. `GET $API_BASE/api/wines?quantity_filter=all&search_term=Verify%20Barolo` still has one row, and its `quantity` is 1. Tomme no longer lists that wine.
- **Proof.** Save the `Opprettet!` snapshot and a screenshot to `$EVIDENCE_DIR/legg-til-vin/`. Save `GET $API_BASE/api/wines/page?search_term=Verify%20Barolo` as `api-page.json`. The item name is `Verify Barolo` and `quantity` is 1.

## Gotchas

- The details block does not send name, type, and producer until all three are non-empty. Wait for that before judging a failed save.
- `Type` must be the English value `Red`, `White`, `Rose`, `Sparkling`, `Dessert`, or `Fortified`. `Rød` fails create.
- The stored rosé type is the English word `Rose`. Typed `Rosé` fails create, the same way `Rød` does.
- Typing `0` in `Antall` shows `Antall må være større enn null` and does not replace the last valid quantity. `Opprett vin` still saves that last valid quantity, usually `1`. The wine is not stored as a hidden zero-quantity bottle from this form.
- The add form also shows `Vintype` under `Forslag`. That select is not the wine `Type` field.
- The form does not navigate away after save.
- The header has no `Legg til` link.
