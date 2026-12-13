(() => {
  "use strict";

  const form = document.getElementById("search-form");
  const input = document.getElementById("username");
  const button = document.getElementById("search-button");
  const message = document.getElementById("message");
  const result = document.getElementById("result");
  const avatar = document.getElementById("avatar");
  const downloadLink = document.getElementById("download-link");
  const profileUsername = document.getElementById("profile-username");

  // Stop safely if the page markup and script version do not match.
  const required = { form, input, button, message, result, avatar, downloadLink, profileUsername };
  const missing = Object.entries(required).filter(([, element]) => !element).map(([name]) => name);
  if (missing.length) {
    console.error("InstaProfileViewer: missing page elements:", missing.join(", "));
    return;
  }

  function showMessage(text, type = "error") {
    message.textContent = text;
    message.className = `message ${type}`;
    message.hidden = false;
  }

  function hideMessage() {
    message.hidden = true;
    message.textContent = "";
  }

  function setLoading(loading) {
    button.disabled = loading;
    button.classList.toggle("loading", loading);
  }

  avatar.addEventListener("error", () => {
    result.hidden = true;
    showMessage("عکس این حساب پیدا نشد یا سرویس فعلاً نمی‌تواند آن را دریافت کند. نام کاربری را بررسی کن و دوباره تلاش کن.");
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const username = input.value.trim().replace(/^@/, "");
    if (!/^[A-Za-z0-9._]{1,30}$/.test(username)) {
      result.hidden = true;
      showMessage("لطفاً یک نام کاربری معتبر وارد کن.");
      return;
    }

    hideMessage();
    result.hidden = true;
    setLoading(true);

    try {
      const response = await fetch(`/api/profile/${encodeURIComponent(username)}`, {
        headers: { "Accept": "application/json" },
        cache: "no-store"
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "جستجو ناموفق بود.");
      if (!data.profile_picture_url || !data.username) {
        throw new Error("پاسخ سرویس کامل نیست. لطفاً کمی بعد دوباره تلاش کن.");
      }

      avatar.src = `/image/${encodeURIComponent(data.username)}?v=${Date.now()}`;
      avatar.alt = `عکس پروفایل @${data.username}`;
      profileUsername.textContent = "@" + data.username;
      downloadLink.href = `/download/${encodeURIComponent(data.username)}`;
      result.hidden = false;
      result.scrollIntoView({ behavior: "smooth", block: "nearest" });
    } catch (error) {
      showMessage(error.message || "خطای غیرمنتظره‌ای رخ داد.");
    } finally {
      setLoading(false);
    }
  });
})();