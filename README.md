# lol😆

## Run locally

1. Install Python 3.11 and the packages in `requirements.txt`.
2. Set `ADMIN_PASSWORD` to a private password with at least 12 characters.
3. Start the app with `python app.py`.
4. Open the address shown in the process log. The web server listens on `PORT` (default `8080`).

For local data persistence, set `DATA_DIR=./data`. If it is unset, data is stored beside the app.

## Deploy on Railway

The included `railway.json` selects the Dockerfile and starts `python app.py`. Add an `ADMIN_PASSWORD` service variable before deploying. Railway supplies `PORT` automatically.

Attach a Railway Volume mounted at `/app/data` to preserve users, teams, tokens, and history across redeploys. The app detects `RAILWAY_VOLUME_MOUNT_PATH` and uses that folder for state. It copies existing state files into the volume the first time it starts, when the matching volume file does not exist.

The admin password must be at least 12 characters. `API_HEX_KEY`, `API_SECRET_KEY`, and `CLIENT_SECRET` are optional overrides for the upstream guest-auth settings.

## User and data notes

- User passwords are stored as salted PBKDF2 hashes. Existing SHA-256 password hashes are upgraded after a successful login.
- New registrations receive 20 starter credits, matching the existing account flow.
- User dashboards and account actions are scoped to the signed-in user's squads. Admin routes require an admin session.
- Session cookies use `HttpOnly`, `SameSite=Lax`, and `Secure` when the request is served over HTTPS.
