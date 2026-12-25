# Logg inn

A person opens Vin, enters a bruker-ID and a password, and lands on the signed-in front page.

## Sub-features

- `login-form` signs in from `/innlogging` and shows the front page with `Legg inn`, `Ta ut`, and `Samling`.
- `login-bad-password` stays on the form and shows an error.
- `no-self-signup` shows no way to create an account.

## How to get to it (user POV)

- Open `$UI_BASE/innlogging`.
- From a signed-out page, choose `Logg inn` in the header.

## Driving it with the browser

Preconditions:

- `vin-verify doctor` is ok.
- `vin-verify seed` has created `vin-verify`.

- **Form entry.** Open `$UI_BASE/innlogging`. The page shows the hero heading `Vin` and the form heading `Logg inn`.
- **Sign in.** Fill `Bruker-ID` with `vin-verify` and `Passord` with `VerifyVin1`. Choose the button `Logg inn`. The next screen is `$UI_BASE/`, with the heading `Vin`, the text `Hold orden på vinsamlingen — drikkevindu, beholdning og smaksnotater på ett sted.`, and the buttons `Legg inn`, `Ta ut`, and `Samling`.
- **Bad password.** Open `/innlogging` again after `Logg ut`. Fill `Bruker-ID` with `vin-verify` and `Passord` with `feil-passord`. Choose `Logg inn`. The heading stays `Logg inn` and the error `Ugyldig bruker-ID eller passord.` is visible.
- **No sign-up.** Signed out, `/innlogging` has no link named `Opprett konto`. The text below the form reads `Ny her? Spør den som drifter Vin om en konto.` Open `$UI_BASE/registrer`. The heading is `Fant ikke siden` and the URL stays `/registrer`.
- **Too many attempts.** The sixth login from one IP inside 10 minutes shows `For mange innloggingsforsøk. Prøv igjen senere.` Seed already used one attempt.
- **Proof.** Save an ARIA snapshot and a screenshot of the signed-in front page to `$EVIDENCE_DIR/logg-inn/`.

## Gotchas

- A bad password and an unknown bruker-ID use the same error text: `Ugyldig bruker-ID eller passord.`
- The header link `Logg inn` is absent after a successful sign-in. `Logg ut` is the way back to the form.
- A signed-in visit to `/innlogging` redirects to `/`. Log out before the bad-password or rate-limit steps.
- `/api/auth/login` counts every attempt from one IP, including seed and successful sign-ins. Leave the rate-limit step until the other journeys that need a login are done.
- Do not type the password into a note or a screenshot filename.
