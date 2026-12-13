# InstaProfileViewer

A Persian (RTL) web application for looking up and downloading Instagram profile pictures by username.

## How it works

The app uses [Unavatar](https://unavatar.io) to resolve Instagram profile pictures. No Meta developer app, Instagram professional account, access token, or Instagram password is required.

The free anonymous Unavatar tier is limited to 25 requests per day per IP address. Free usage also requires a visible attribution link to Unavatar; the app includes that link in the footer. Availability is not guaranteed for every account. Private, restricted, unavailable, or otherwise unsupported profiles may not return an image.

## Requirements

- Python 3.10+
- An internet connection so the app can reach Unavatar

## Run locally

1. Clone this repository.
2. Create and activate a virtual environment.
3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. (Optional) Copy `.env.example` to `.env` and set `PORT`.
5. Start the server:

   ```bash
   python app.py
   ```

6. Open http://127.0.0.1:5000

## Configuration

- `PORT`: Optional server port (defaults to 5000).
- No Instagram or Meta credentials are required.

## Deployment

Deploy as a Python web service. The included Gunicorn configuration reads the hosting platform's `PORT` environment variable:

```bash
gunicorn --config gunicorn.conf.py app:app
```

## Privacy and responsible use

The app does not ask for or store Instagram passwords. Use it responsibly, respect profile owners' privacy and rights, and follow Instagram's and Unavatar's applicable terms. The image lookup is provided by an independent third-party service, not by Meta.
