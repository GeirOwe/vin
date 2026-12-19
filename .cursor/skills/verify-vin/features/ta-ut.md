# Ta ut

A person scans a bottle from the front page, sees the wine and how many bottles remain, and takes bottles out one at a time.

## Sub-features

- `takeout-scan` opens the scan screen from `Ta ut`.
- `takeout-one` reduces the shown quantity by 1.
- `takeout-done` returns to the front page.

## How to get to it (user POV)

- Choose `Ta ut` on the front page.
- Open `$UI_BASE/ta-ut`.

## Driving it with the browser

Preconditions:

- `vin-verify doctor` is ok.
- `vin-verify seed` has created `Barolo Riserva` with quantity 1.
- The browser is signed in as `vin-verify`.

- **Open take out.** Choose `Ta ut` on `$UI_BASE/`. The heading `Ta ut` is visible, with `Ta bilde` and `Last opp bilde`.
- **Need a match.** A full take-out needs a photo whose barcode or label matches a wine in the collection. If the isolated browser cannot supply that photo, record the scan screen and stop. Do not mark wine-detail quantity buttons as covering this journey.
- **See wine and quantity.** After a matching photo, only the wine name and `Antall` are shown, with `Ta ut` and `Ferdig`.
- **Take one.** Choose `Ta ut`. `Antall` drops by 1.
- **Done.** Choose `Ferdig`. The front page with `Legg inn`, `Ta ut`, and `Samling` is visible.
- **Proof.** Save a snapshot and a screenshot to `$EVIDENCE_DIR/ta-ut/`.

## Gotchas

- The isolated browser has no camera. `Last opp bilde` is the path this harness can drive.
- Seeded wines have no product number. A barcode match needs a wine stored with that varenummer.
- Label reading needs `XAI_API_KEY`. Without it, a photo with no barcode cannot identify the wine.
