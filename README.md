# InstaProfileViewer

A Persian (RTL) Flask web app for public Instagram profile-picture lookup, with a server-side Zernio integration for checking connected Instagram professional accounts.

## Features
- Look up and download an accessible public Instagram profile picture by username.
- Test the Zernio API key from the server.
- List Instagram accounts connected to the Zernio workspace.
- Check account connection health, token validity, and granted posting/analytics permissions.
- The Zernio test endpoint is read-only: it does not publish posts or send messages.

## Zernio setup
1. Create an API key in the [Zernio dashboard](https://zernio.com/dashboard/api-keys).
2. In your hosting provider's environment settings, add `ZERNIO_API_KEY` with your private API key.
3. Redeploy/restart the service.
4. Open the app and press **تست اتصال** in the Zernio panel.

For local development, copy `.env.example` to `.env`, set `ZERNIO_API_KEY`, and load it into your shell environment. The app reads the key from the server environment.

**Security:** Never commit the real API key, paste it into frontend JavaScript, or expose it in screenshots. The key is read only by Flask on the server.

## What the Zernio test checks
- API authentication: `GET /v1/users/me`
- Workspace profiles: `GET /v1/profiles`
- Connected Instagram accounts: `GET /v1/accounts?platform=instagram`
- Per-account health and permissions: `GET /v1/accounts/{accountId}/health`

The result depends on the permissions granted when the Instagram account was connected and whether the Zernio plan includes analytics. A connected account does not imply access to arbitrary Instagram usernames.

## Existing public profile lookup
The profile-picture lookup remains a separate feature and continues to use anonymous Instaloader access. Instagram may rate-limit or block anonymous requests. Private or restricted profiles are not supported by that lookup.

## Run locally
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000.

## Deployment
The included Render configuration starts Flask with Gunicorn. Add `ZERNIO_API_KEY` as a secret environment variable in Render; do not put the value in `render.yaml`.
