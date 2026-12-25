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
- **See wine and quantity.** After a matching photo, the heading `Ta ut` stays, and the wine name, `Antall: {n}`, `Ta ut`, and `Ferdig` are shown. If more than one cellar wine matches, `Velg vin` appears first.
- **Take one.** Choose `Ta ut`. The number after `Antall:` drops by 1. When it reaches 0, `Ta ut` is disabled.
- **Done.** Choose `Ferdig`. The front page with `Legg inn`, `Ta ut`, and `Samling` is visible.
- **Proof.** Save a snapshot and a screenshot to `$EVIDENCE_DIR/ta-ut/`.

## Gotchas

- The isolated browser has no camera. `Ta bilde` opens a file picker with capture. `Last opp bilde` is the path this harness can drive.
- Seeded wines have no product number. A stored `varenummer` match is tried first. If that misses, Vinmonopolet lookup can still match by name, producer, and vintage when `VINMONOPOLET_API_KEY` is set.
- Label reading needs `XAI_API_KEY`. Without it, a photo with no barcode shows `XAI_API_KEY is not configured. Set it on the backend environment.`
