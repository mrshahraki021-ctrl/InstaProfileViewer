import os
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
ZERNIO_API_BASE = "https://zernio.com/api/v1"

LOADER = instaloader.Instaloader(
    download_pictures=False, download_videos=False, download_video_thumbnails=False,
    download_geotags=False, download_comments=False, save_metadata=False,
    compress_json=False, max_connection_attempts=1, request_timeout=REQUEST_TIMEOUT,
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
    profile = instaloader.Profile.from_username(LOADER.context, username)
    picture_url = profile.profile_pic_url
    parsed = urlparse(picture_url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not (host.endswith(".cdninstagram.com") or host.endswith(".fbcdn.net")):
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


def zernio_request(path: str, params: dict | None = None):
    api_key = os.getenv("ZERNIO_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("ZERNIO_API_KEY_MISSING")
    response = requests.get(
        f"{ZERNIO_API_BASE}/{path.lstrip('/')}",
        headers={"Authorization": f"Bearer {api_key}", "Accept": "application/json"},
        params=params or {}, timeout=REQUEST_TIMEOUT,
    )
    try:
        payload = response.json()
    except ValueError:
        payload = {}
    if response.status_code == 401:
        raise PermissionError("کلید API زرنـیو معتبر نیست یا منقضی شده است.")
    if response.status_code == 403:
        raise PermissionError("کلید API به این بخش دسترسی ندارد؛ سطح دسترسی آن را در Zernio بررسی کن.")
    if response.status_code == 429:
        raise RuntimeError("محدودیت تعداد درخواست Zernio فعال شده است؛ کمی بعد دوباره تلاش کن.")
    if not response.ok:
        detail = payload.get("error") or payload.get("message") or f"HTTP {response.status_code}"
        raise RuntimeError(f"پاسخ Zernio: {detail}")
    return payload


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/zernio/status")
def zernio_status():
    if not os.getenv("ZERNIO_API_KEY", "").strip():
        return jsonify({
            "connected": False, "code": "api_key_missing",
            "error": "کلید Zernio هنوز روی سرور تنظیم نشده است.",
            "setup": "در تنظیمات Environment سرویس، متغیر ZERNIO_API_KEY را اضافه کن.",
        }), 503
    try:
        user = zernio_request("users/me")
        profiles_response = zernio_request("profiles")
        profiles = profiles_response.get("profiles", [])
        profile_names = {p.get("_id"): p.get("name", "بدون نام") for p in profiles if p.get("_id")}
        accounts_response = zernio_request("accounts", {"platform": "instagram"})
        instagram_accounts = []
        for account in accounts_response.get("accounts", []):
            account_id = account.get("_id")
            item = {
                "username": account.get("username"),
                "display_name": account.get("displayName"),
                "profile_name": profile_names.get(account.get("profileId"), "—"),
                "active": account.get("isActive", True),
            }
            if account_id:
                try:
                    health = zernio_request(f"accounts/{account_id}/health")
                    permissions = health.get("permissions") or {}
                    item["health"] = {
                        "status": health.get("status"),
                        "token_valid": (health.get("tokenStatus") or {}).get("valid"),
                        "can_post": permissions.get("canPost"),
                        "can_fetch_analytics": permissions.get("canFetchAnalytics"),
                        "missing_required": permissions.get("missingRequired", []),
                        "issues": health.get("issues", []),
                    }
                except Exception as health_error:
                    item["health_error"] = str(health_error)
            instagram_accounts.append(item)
        return jsonify({
            "connected": True,
            "user": {"name": user.get("name"), "role": user.get("role"), "workspace": user.get("workspaceName")},
            "profiles_count": len(profiles),
            "accounts": instagram_accounts,
            "has_analytics_access": accounts_response.get("hasAnalyticsAccess"),
        })
    except PermissionError as exc:
        return jsonify({"connected": False, "error": str(exc)}), 403
    except requests.Timeout:
        return jsonify({"connected": False, "error": "پاسخ Zernio دیر رسید؛ دوباره تلاش کن."}), 504
    except requests.RequestException:
        app.logger.exception("Zernio network request failed")
        return jsonify({"connected": False, "error": "ارتباط با سرور Zernio برقرار نشد."}), 502
    except Exception as exc:
        if str(exc) == "ZERNIO_API_KEY_MISSING":
            return jsonify({"connected": False, "error": "کلید API تنظیم نشده است."}), 503
        app.logger.exception("Zernio status check failed")
        return jsonify({"connected": False, "error": str(exc)}), 502


@app.get("/api/profile/<username>")
def profile(username):
    username = normalize_username(username)
    if not USERNAME_RE.fullmatch(username):
        return jsonify({"error": "نام کاربری معتبر نیست."}), 400
    try:
        return jsonify({"username": username, "profile_picture_url": get_profile_picture_url(username)})
    except Exception as exc:
        message, status = profile_error_message(exc)
        app.logger.warning("Profile lookup failed for %s: %s", username, exc)
        return jsonify({"error": message}), status


@app.get("/image/<username>")
def image(username):
    username = normalize_username(username)
    if not USERNAME_RE.fullmatch(username):
        return jsonify({"error": "نام کاربری معتبر نیست."}), 400
    try:
        picture_url = get_profile_picture_url(username)
        response = requests.get(picture_url, headers={"User-Agent": "Mozilla/5.0 InstaProfileViewer/1.0"},
                                timeout=REQUEST_TIMEOUT, stream=True)
        response.raise_for_status()
        content_type = response.headers.get("Content-Type", "").split(";")[0].lower()
        if not content_type.startswith("image/"):
            response.close()
            return jsonify({"error": "تصویر معتبری دریافت نشد."}), 404
        content, total = BytesIO(), 0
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
        return send_file(content, mimetype=content_type, as_attachment=False, max_age=300)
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
        response = requests.get(picture_url, headers={"User-Agent": "Mozilla/5.0 InstaProfileViewer/1.0"},
                                timeout=REQUEST_TIMEOUT, stream=True)
        response.raise_for_status()
        content_type = response.headers.get("Content-Type", "").split(";")[0].lower()
        if not content_type.startswith("image/"):
            response.close()
            return jsonify({"error": "تصویر معتبری دریافت نشد."}), 404
        content, total = BytesIO(), 0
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
        return send_file(content, mimetype=content_type, as_attachment=True,
                         download_name=f"{username}_profile{extension}")
    except Exception as exc:
        message, status = profile_error_message(exc)
        app.logger.warning("Profile image download failed for %s: %s", username, exc)
        return jsonify({"error": message}), status


@app.errorhandler(413)
def too_large(_error):
    return jsonify({"error": "درخواست بیش از حد بزرگ است."}), 413


if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
