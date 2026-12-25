# Kode på flasken

On the add form, a typed product number fills the wine fields from Vinmonopolet. The camera button is on the same form. This harness types the code.

## Sub-features

- `code-fills-form` writes the product fields into the add form.
- `code-leaves-quantity` leaves `Antall` for the person to type.

## How to get to it (user POV)

- Choose `Legg inn` on the front page.
- Open `$UI_BASE/legg-til`.

## Driving it with the browser

Preconditions:

- `vin-verify doctor` is ok.
- The browser is signed in as `vin-verify`.
- The API process can reach Vinmonopolet and has `VINMONOPOLET_API_KEY`.

- **Open the form.** Go to `$UI_BASE/legg-til`. The heading `Skann` is visible, with `Skann kode` and `Skann etikett` as the two choices.
- **Type the code.** Fill `Kode på flasken` with `21159501`. Choose `Hent fra Vinmonopolet`.
- **See the fields.** `Navn` becomes `La Dame de Montrose 2023`, `Type` becomes `Red`, and the text `Passer til Storfe, Storvilt, Svin` is visible.
- **Quantity stays 1.** `Antall` remains `1` unless the person changes it. Saving is the `legg-til-vin` journey.
- **Proof.** Save a snapshot and a screenshot of the filled form to `$EVIDENCE_DIR/kode-paa-flasken/`.

## Gotchas

- The isolated browser has no camera. Choosing `Skann kode` shows `Kameraet ble ikke åpnet. Ta bilde av strekkoden, eller skriv varenummeret.` and the fallback `Ta bilde av strekkoden`. Typing the code is the path this file drives.
- A name, producer, and vintage already on the form are not enough to find the bottle. The field needs a product number, a barcode, or a Vinmonopolet URL.
- Without `VINMONOPOLET_API_KEY`, lookup shows `VINMONOPOLET_API_KEY er ikke satt.` and the form fields stay empty. Record that missing key. Do not treat the empty form as a filled lookup.
- The filled name, type, and `Passer til` line come from the live Vinmonopolet response for `21159501`.
