# Drikkevindu

The drinking-window screen lists bottles on three tabs: ready, drink soon, and not ready yet. A bottle can match more than one tab.

## Sub-features

- `window-ready` shows the ready tab.
- `window-approaching` shows the approaching tab.
- `window-not-ready` shows the not-ready tab.

## How to get to it (user POV)

- Choose `Drikkevindu` in the header.
- Open `$UI_BASE/drikkevindu`.

## Driving it with the browser

Preconditions:

- `vin-verify doctor` is ok.
- The browser is signed in as `vin-verify`.
- The seeded wines have no drink-after or drink-before dates. Each tab is therefore an empty state unless this journey first creates a wine with those dates through `legg-til-vin`. If those dates were not created, record the empty state and the missing dates in Gotchas. Do not treat the empty state as proof that a dated wine was classified.

- **Open the screen.** Go to `$UI_BASE/drikkevindu`. The heading is `Drikkevindu`.
- **Ready.** The tab `Klar` is selected. On a seed-only cellar the text is `Ingen viner er klare til å drikke nå.`
- **Approaching.** Choose `Drikk nå`. On a seed-only cellar the text is `Ingen viner nærmer seg drikkefrist.`
- **Not ready.** Choose `Vent`. On a seed-only cellar the text is `Ingen viner er fortsatt under modning.`
- **Dated wines.** To prove classification, open `$UI_BASE/legg-til` and create quantity-1 wines with `Drikk etter` and `Drikk før`. A wine whose window covers today and ends more than 30 days out appears on `Klar`. A wine whose `Drikk før` is within 30 days appears on `Drikk nå`. A wine whose `Drikk etter` is still in the future appears on `Vent`.
- **Proof.** Save one snapshot per tab under `$EVIDENCE_DIR/drikkevindu/`.

## Gotchas

- A wine with quantity 0 or no quantity is left out of these tabs.
- A wine with no dates matches none of the three statuses.
- The tabs are separate filters. A wine that is ready and also has `Drikk før` within 30 days appears on both `Klar` and `Drikk nå`.
- The seeded `Barolo Riserva` and `Chablis` have no dates. They do not prove classification.
- On the add form, fill `Type`, not the `Vintype` select under `Forslag`.
