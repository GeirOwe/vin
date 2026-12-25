# Drift

An operator opens account admin on the API host, logs in with `ADMIN_SECRET`, and creates or deletes Vin users.

## Sub-features

- `drift-login` logs in with the admin secret and shows the user table.
- `drift-wrong-secret` stays on the login form and shows an error.
- `drift-create-user` creates a user who can then log in at `$UI_BASE/innlogging`.
- `drift-delete-user` deletes a user and their wines after the bruker-ID is typed.
- `drift-logout` returns to the login form.

## How to get to it (user POV)

- Open `$DRIFT_URL`. The UI has no link to it.

## Driving it with the browser

Preconditions:

- `vin-verify doctor` is ok.
- `vin-verify seed` has created `vin-verify` with two wines.

- **Wrong secret.** Open `$DRIFT_URL`. The heading is `Vin drift`. Fill `Admin-hemmelighet` with `feil`. Choose `Logg inn`. The text `Feil admin-hemmelighet.` appears and the form stays.
- **Login.** Fill `Admin-hemmelighet` with the contents of `$ADMIN_SECRET_FILE`. Choose `Logg inn`. The heading `Brukere` appears with a row for `vin-verify` and `2` in the `Viner` column.
- **Create.** Under `Ny bruker`, fill `Bruker-ID` with `drift-ny`, `Passord` and `Gjenta passord` with `DriftNy123`. Choose `Opprett bruker`. The text `Opprettet drift-ny.` appears and the table has a `drift-ny` row.
- **Log in as the new user.** Sign out of any other Vin session first. Open `$UI_BASE/innlogging` and log in as `drift-ny` / `DriftNy123`. The front page with `Legg inn`, `Ta ut`, and `Samling` opens.
- **Delete.** Back on `$DRIFT_URL`, choose `Slett vin-verify`. The box reads `Slette vin-verify og 2 viner? Dette kan ikke angres.` `Slett for godt` stays disabled until `Skriv bruker-ID-en for å bekrefte` holds exactly `vin-verify`. Choose `Slett for godt`. The text `Slettet vin-verify.` appears and the row is gone.
- **Logout.** Choose `Logg ut`. The login form returns, and a reload still shows the login form.
- **Proof.** Save an ARIA snapshot and a screenshot after create and after delete to `$EVIDENCE_DIR/drift/`. After the delete, `POST $API_BASE/api/auth/login` as `vin-verify` returns 401. Record that status in `notes.txt`.

## Gotchas

- The admin cookie is `Secure`, `SameSite=Strict`, and scoped to `Path=/api/drift`. Chrome stores it on `http://127.0.0.1`. Do not drive `/drift` through the UI port.
- The cookie expires after 15 minutes. A 401 after that shows the login form again.
- `/api/drift/login` allows 5 attempts per 10 minutes per IP. Seed used one.
- Never type the admin secret into a note, a screenshot filename, or a log.
- `Viner` counts wine rows, not bottles. The confirm text uses that same count. After seed alone the count is `2`. Later journeys that add wines raise it.
- The delete confirm field label contains `bruker-ID`. Fill the `Ny bruker` field named `Bruker-ID`, not `Skriv bruker-ID-en for å bekrefte`.
- A signed-in visit to `$UI_BASE/innlogging` never shows the login form. Log out before signing in as `drift-ny`.
