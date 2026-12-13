import os
import re
from urllib.parse import urlparse

import requests
from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, send_file
from io import BytesIO

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

USERNAME_RE = re.compile(r"^[A-Za-z0-9._]{1,30}$")
GRAPH_VERSION = os.getenv("META_GRAPH_VERSION", "v23.0")
GRAPH_BASE = f"https://graph.facebook.com/{GRAPH_VERSION}"
REQUEST_TIMEOUT = 15


class InstagramAPIError(Exception):
    pass


def get_profile(username: str) -> dict:
    token = os.getenv("META_ACCESS_TOKEN", "").strip()
    account_id = os.getenv("IG_BUSINESS_ACCOUNT_ID", "").strip()
    if not token or not account_id:
        raise InstagramAPIError(
            "تنظیمات API کامل نیست. مدیر سایت باید META_ACCESS_TOKEN و "
            "IG_BUSINESS_ACCOUNT_ID را در متغیرهای محیطی تنظیم کند."
        )

    fields = (
        f"business_discovery.username({username})"
        "{username,name,profile_picture_url,followers_count,"
        "follows_count,media_count,biography,website}"
    )
    try:
        response = requests.get(
            f"{GRAPH_BASE}/{account_id}",
            params={"fields": fields, "access_token": token},
            timeout=REQUEST_TIMEOUT,
        )
    except requests.RequestException as exc:
        raise InstagramAPIError("ارتباط با سرویس Meta برقرار نشد. دوباره تلاش کنید.") from exc

    try:
        payload = response.json()
    except ValueError as exc:
        raise InstagramAPIError("پاسخ نامعتبر از سرویس Meta دریافت شد.") from exc

    if response.status_code >= 400 or "error" in payload:
        error = payload.get("error", {})
        code = error.get("code")
        if code in (100, 803):
            message = "حساب پیدا نشد یا از طریق Business Discovery قابل دسترسی نیست."
        elif code in (190,):
            message = "توکن Meta معتبر نیست یا منقضی شده است."
        elif code in (10, 200, 2207008):
            message = "مجوزهای API برای این درخواست کافی نیست."
        else:
            message = error.get("message", "درخواست از طرف Meta پذیرفته نشد.")
        raise InstagramAPIError(message)

    profile = payload.get("business_discovery")
    if not profile:
        raise InstagramAPIError("اطلاعات پروفایل در پاسخ API وجود ندارد.")
    return profile


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/profile/<username>")
def profile(username):
    username = username.strip().lstrip("@")
    if not USERNAME_RE.fullmatch(username):
        return jsonify({"error": "نام کاربری معتبر نیست."}), 400
    try:
        data = get_profile(username)
    except InstagramAPIError as exc:
        return jsonify({"error": str(exc)}), 400

    return jsonify({
        "username": data.get("username", username),
        "name": data.get("name", ""),
        "profile_picture_url": data.get("profile_picture_url", ""),
        "followers_count": data.get("followers_count"),
        "follows_count": data.get("follows_count"),
        "media_count": data.get("media_count"),
        "biography": data.get("biography", ""),
        "website": data.get("website", ""),
    })


@app.get("/download/<username>")
def download(username):
    username = username.strip().lstrip("@")
    if not USERNAME_RE.fullmatch(username):
        return jsonify({"error": "نام کاربری معتبر نیست."}), 400
    try:
        data = get_profile(username)
    except InstagramAPIError as exc:
        return jsonify({"error": str(exc)}), 400

    image_url = data.get("profile_picture_url")
    if not image_url:
        return jsonify({"error": "لینک تصویر پروفایل در دسترس نیست."}), 404

    parsed = urlparse(image_url)
    host = (parsed.hostname or "").lower()
    allowed = host.endswith(".cdninstagram.com") or host.endswith(".fbcdn.net")
    if parsed.scheme != "https" or not allowed:
        return jsonify({"error": "میزبان تصویر مورد تأیید نیست."}), 400

    try:
        response = requests.get(image_url, timeout=REQUEST_TIMEOUT, stream=True)
        response.raise_for_status()
        content_type = response.headers.get("Content-Type", "")
        if not content_type.startswith("image/"):
            return jsonify({"error": "فایل دریافتی تصویر معتبر نیست."}), 502
        chunks = []
        total = 0
        for chunk in response.iter_content(chunk_size=64 * 1024):
            if not chunk:
                continue
            total += len(chunk)
            if total > 10 * 1024 * 1024:
                return jsonify({"error": "حجم تصویر بیش از حد مجاز است."}), 413
            chunks.append(chunk)
        content = b"".join(chunks)
    except requests.RequestException:
        return jsonify({"error": "دریافت تصویر از سرویس Meta ناموفق بود."}), 502

    return send_file(
        BytesIO(content),
        mimetype=content_type,
        as_attachment=True,
        download_name=f"{username}_profile.jpg",
    )


@app.errorhandler(413)
def too_large(_error):
    return jsonify({"error": "درخواست بیش از حد بزرگ است."}), 413


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
