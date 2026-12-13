import re
from io import BytesIO
from mimetypes import guess_extension

import requests
from flask import Flask, jsonify, render_template, send_file

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

USERNAME_RE = re.compile(r"^[A-Za-z0-9._]{1,30}$")
UNAVATAR_BASE = "https://unavatar.io/instagram"
REQUEST_TIMEOUT = 20
MAX_IMAGE_SIZE = 10 * 1024 * 1024


def normalize_username(value: str) -> str:
    return value.strip().lstrip("@")


def avatar_url(username: str) -> str:
    return f"{UNAVATAR_BASE}/{username}?fallback=false"


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/profile/<username>")
def profile(username):
    username = normalize_username(username)
    if not USERNAME_RE.fullmatch(username):
        return jsonify({"error": "نام کاربری معتبر نیست."}), 400

    return jsonify({
        "username": username,
        "profile_picture_url": avatar_url(username),
    })


@app.get("/download/<username>")
def download(username):
    username = normalize_username(username)
    if not USERNAME_RE.fullmatch(username):
        return jsonify({"error": "نام کاربری معتبر نیست."}), 400

    try:
        response = requests.get(
            avatar_url(username),
            headers={"User-Agent": "InstaProfileViewer/1.0"},
            timeout=REQUEST_TIMEOUT,
            stream=True,
            allow_redirects=True,
        )
        response.raise_for_status()

        content_type = response.headers.get("Content-Type", "").split(";")[0].lower()
        if not content_type.startswith("image/"):
            response.close()
            return jsonify({"error": "برای این نام کاربری تصویر معتبری پیدا نشد."}), 404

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
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else 502
        if status == 404:
            return jsonify({"error": "تصویر این پروفایل پیدا نشد یا قابل‌دسترسی نیست."}), 404
        return jsonify({"error": "سرویس دریافت تصویر فعلاً پاسخ‌گو نیست. کمی بعد دوباره تلاش کن."}), 502
    except requests.RequestException:
        return jsonify({"error": "ارتباط با سرویس دریافت تصویر برقرار نشد. دوباره تلاش کن."}), 502


@app.errorhandler(413)
def too_large(_error):
    return jsonify({"error": "درخواست بیش از حد بزرگ است."}), 413


if __name__ == "__main__":
    import os

    port = int(os.getenv("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
