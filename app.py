import re
import threading
import time
from io import BytesIO
from mimetypes import guess_extension
from urllib.parse import urlparse

import instaloader
import requests
from flask import Flask, jsonify, render_template, send_file

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

USERNAME_RE = re.compile(r"^[A-Za-z0-9._]{1,30}$")
REQUEST_TIMEOUT = 20
MAX_IMAGE_SIZE = 10 * 1024 * 1024
CACHE_TTL_SECONDS = 900

# One anonymous Instaloader context per worker. No Instagram login or cookies.
LOADER = instaloader.Instaloader(
    download_pictures=False,
    download_videos=False,
    download_video_thumbnails=False,
    download_geotags=False,
    download_comments=False,
    save_metadata=False,
    compress_json=False,
    max_connection_attempts=1,
    request_timeout=REQUEST_TIMEOUT,
)
PROFILE_CACHE = {}
CACHE_LOCK = threading.Lock()


def normalize_username(value: str) -> str:
    return value.strip().lstrip("@")


def get_profile_picture_url(username: str) -> str:
    now = time.monotonic()
    with CACHE_LOCK:
        cached = PROFILE_CACHE.get(username.lower())
        if cached and now - cached[0] < CACHE_TTL_SECONDS:
            return cached[1]

    # Instaloader reads public profile data without logging into Instagram.
    profile = instaloader.Profile.from_username(LOADER.context, username)
    picture_url = profile.profile_pic_url
    parsed = urlparse(picture_url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not (
        host.endswith(".cdninstagram.com") or host.endswith(".fbcdn.net")
    ):
        raise ValueError("آدرس تصویر دریافتی معتبر نیست.")

    with CACHE_LOCK:
        PROFILE_CACHE[username.lower()] = (now, picture_url)
    return picture_url


def profile_error_message(exc: Exception) -> tuple[str, int]:
    if isinstance(exc, instaloader.exceptions.ProfileNotExistsException):
        return "این نام کاربری پیدا نشد یا پروفایل عمومی در دسترس نیست.", 404
    if isinstance(exc, instaloader.exceptions.LoginRequiredException):
        return "اینستاگرام برای نمایش این پروفایل ورود می‌خواهد؛ دریافت ناشناس ممکن نیست.", 403
    if isinstance(exc, instaloader.exceptions.InstaloaderException):
        return "اینستاگرام فعلاً درخواست را محدود کرده است. کمی بعد دوباره تلاش کن.", 503
    if isinstance(exc, requests.RequestException):
        return "ارتباط با اینستاگرام برقرار نشد. کمی بعد دوباره تلاش کن.", 502
    return "دریافت عکس پروفایل ناموفق بود. لطفاً کمی بعد دوباره تلاش کن.", 502


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/profile/<username>")
def profile(username):
    username = normalize_username(username)
    if not USERNAME_RE.fullmatch(username):
        return jsonify({"error": "نام کاربری معتبر نیست."}), 400

    try:
        picture_url = get_profile_picture_url(username)
        return jsonify({
            "username": username,
            "profile_picture_url": picture_url,
        })
    except Exception as exc:
        message, status = profile_error_message(exc)
        app.logger.warning("Profile lookup failed for %s: %s", username, exc)
        return jsonify({"error": message}), status


@app.get("/image/<username>")
def image(username):
    """Serve the avatar through this site so mobile browsers do not fetch Instagram directly."""
    username = normalize_username(username)
    if not USERNAME_RE.fullmatch(username):
        return jsonify({"error": "نام کاربری معتبر نیست."}), 400

    try:
        picture_url = get_profile_picture_url(username)
        response = requests.get(
            picture_url,
            headers={"User-Agent": "Mozilla/5.0 InstaProfileViewer/1.0"},
            timeout=REQUEST_TIMEOUT,
            stream=True,
        )
        response.raise_for_status()

        content_type = response.headers.get("Content-Type", "").split(";")[0].lower()
        if not content_type.startswith("image/"):
            response.close()
            return jsonify({"error": "تصویر معتبری دریافت نشد."}), 404

        content = BytesIO()
        total = 0
        for chunk in response.iter_content(chunk_size=64 * 1024):
            if not chunk:
                continue
            total += len(chunk)
            if total > MAX_IMAGE_SIZE:
                response.close()
                return jsonify({"error": "حجم تصویر بیش از حد مجاز است."}), 413
            content.write(chunk)
        response.close()

        if total == 0:
            return jsonify({"error": "تصویر پروفایل خالی دریافت شد."}), 404

        content.seek(0)
        return send_file(
            content,
            mimetype=content_type,
            as_attachment=False,
            max_age=300,
        )
    except Exception as exc:
        message, status = profile_error_message(exc)
        app.logger.warning("Profile image preview failed for %s: %s", username, exc)
        return jsonify({"error": message}), status


@app.get("/download/<username>")
def download(username):
    username = normalize_username(username)
    if not USERNAME_RE.fullmatch(username):
        return jsonify({"error": "نام کاربری معتبر نیست."}), 400

    try:
        picture_url = get_profile_picture_url(username)
        response = requests.get(
            picture_url,
            headers={"User-Agent": "Mozilla/5.0 InstaProfileViewer/1.0"},
            timeout=REQUEST_TIMEOUT,
            stream=True,
        )
        response.raise_for_status()

        content_type = response.headers.get("Content-Type", "").split(";")[0].lower()
        if not content_type.startswith("image/"):
            response.close()
            return jsonify({"error": "تصویر معتبری دریافت نشد."}), 404

        content = BytesIO()
        total = 0
        for chunk in response.iter_content(chunk_size=64 * 1024):
            if not chunk:
                continue
            total += len(chunk)
            if total > MAX_IMAGE_SIZE:
                response.close()
                return jsonify({"error": "حجم تصویر بیش از حد مجاز است."}), 413
            content.write(chunk)
        response.close()

        if total == 0:
            return jsonify({"error": "تصویر پروفایل خالی دریافت شد."}), 404

        content.seek(0)
        extension = guess_extension(content_type) or ".jpg"
        if extension == ".jpe":
            extension = ".jpg"

        return send_file(
            content,
            mimetype=content_type,
            as_attachment=True,
            download_name=f"{username}_profile{extension}",
        )
    except Exception as exc:
        message, status = profile_error_message(exc)
        app.logger.warning("Profile image download failed for %s: %s", username, exc)
        return jsonify({"error": message}), status


@app.errorhandler(413)
def too_large(_error):
    return jsonify({"error": "درخواست بیش از حد بزرگ است."}), 413


if __name__ == "__main__":
    import os

    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
