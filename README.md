# InstaProfileViewer

A Persian (RTL) web application for looking up and downloading Instagram profile pictures through Meta's official Instagram Graph API.

## Important API limitation

This project does **not** scrape Instagram pages or bypass login, privacy settings, rate limits, challenges, or access controls. Meta's Business Discovery API is limited to eligible public professional accounts and requires an authorized Instagram professional account connected to a Facebook Page, a valid access token, the required permissions, and an Instagram Business Account ID. It cannot retrieve arbitrary private or personal accounts.

## Requirements

- Python 3.10+
- A Meta developer app configured for the Instagram Graph API
- An eligible Instagram professional account connected to a Facebook Page
- An access token with the permissions required by Meta for your app and use case

## Run locally

1. Clone this repository.
2. Create and activate a virtual environment.
3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Copy `.env.example` to `.env` and fill in the values.
5. Start the server:

   ```bash
   python app.py
   ```

6. Open http://127.0.0.1:5000

## Configuration

- `META_ACCESS_TOKEN`: Meta access token. Keep it secret.
- `IG_BUSINESS_ACCOUNT_ID`: Instagram professional account ID connected to your Facebook Page.
- `META_GRAPH_VERSION`: Graph API version supported by your Meta app.
- `PORT`: Optional server port (defaults to 5000).

Never commit your real `.env` file or access token to GitHub.

## Deployment

Deploy as a Python web service (for example, on Render). Set the environment variables in the hosting dashboard and use:

```bash
gunicorn app:app
```

## Privacy and responsible use

Use the service only for accounts and content you are authorized to access. Respect Meta's Platform Terms, Instagram's terms, copyright, and the rights of profile owners. Downloading is offered only for profile-picture URLs returned by the authorized API request.
