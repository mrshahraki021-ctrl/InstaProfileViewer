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
  const zernioButton = document.getElementById("zernio-test-button");
  const zernioMessage = document.getElementById("zernio-message");
  const zernioResult = document.getElementById("zernio-result");
  const zernioWorkspace = document.getElementById("zernio-workspace");
  const zernioAccounts = document.getElementById("zernio-accounts");
  const required = { form, input, button, message, result, avatar, downloadLink, profileUsername };
  const missing = Object.entries(required).filter(([, el]) => !el).map(([name]) => name);
  if (missing.length) { console.error("Missing page elements:", missing.join(", ")); return; }

  function showMessage(target, text, type = "error") {
    target.textContent = text;
    target.className = "message " + type;
    target.hidden = false;
  }
  function setLoading(target, loading) {
    target.disabled = loading;
    target.classList.toggle("loading", loading);
  }

  avatar.addEventListener("error", () => {
    result.hidden = true;
    showMessage(message, "عکس این حساب پیدا نشد یا سرویس فعلاً نمی‌تواند آن را دریافت کند. نام کاربری را بررسی کن و دوباره تلاش کن.");
  });

  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const username = input.value.trim().replace(/^@/, "");
    if (!/^[A-Za-z0-9._]{1,30}$/.test(username)) {
      result.hidden = true;
      showMessage(message, "لطفاً یک نام کاربری معتبر وارد کن.");
      return;
    }
    message.hidden = true;
    result.hidden = true;
    setLoading(button, true);
    try {
      const response = await fetch("/api/profile/" + encodeURIComponent(username), {
        headers: { "Accept": "application/json" }, cache: "no-store"
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "جستجو ناموفق بود.");
      if (!data.profile_picture_url || !data.username) throw new Error("پاسخ سرویس کامل نیست. لطفاً دوباره تلاش کن.");
      avatar.src = "/image/" + encodeURIComponent(data.username) + "?v=" + Date.now();
      avatar.alt = "عکس پروفایل @" + data.username;
      profileUsername.textContent = "@" + data.username;
      downloadLink.href = "/download/" + encodeURIComponent(data.username);
      result.hidden = false;
      result.scrollIntoView({ behavior: "smooth", block: "nearest" });
    } catch (error) {
      showMessage(message, error.message || "خطای غیرمنتظره‌ای رخ داد.");
    } finally { setLoading(button, false); }
  });

  if (zernioButton) {
    zernioButton.addEventListener("click", async () => {
      zernioMessage.hidden = true;
      zernioResult.hidden = true;
      setLoading(zernioButton, true);
      try {
        const response = await fetch("/api/zernio/status", {
          headers: { "Accept": "application/json" }, cache: "no-store"
        });
        const data = await response.json();
        if (!response.ok || !data.connected) throw new Error((data.error || "اتصال Zernio برقرار نشد.") + (data.setup ? " " + data.setup : ""));
        zernioWorkspace.textContent = "فضای کاری: " + (data.user?.workspace || "—") +
          " | کاربر: " + (data.user?.name || "—") + " | پروفایل‌ها: " + (data.profiles_count ?? 0);
        zernioAccounts.innerHTML = "";
        if (!Array.isArray(data.accounts) || data.accounts.length === 0) {
          const empty = document.createElement("p");
          empty.className = "empty-accounts";
          empty.textContent = "اتصال API موفق بود، اما حساب اینستاگرامی در این فضای کاری پیدا نشد.";
          zernioAccounts.appendChild(empty);
        } else {
          data.accounts.forEach((account) => {
            const card = document.createElement("article");
            card.className = "account-card";
            const title = document.createElement("strong");
            title.textContent = account.username ? "@" + account.username : (account.display_name || "حساب اینستاگرام");
            const subtitle = document.createElement("span");
            subtitle.textContent = "پروفایل: " + (account.profile_name || "—");
            const health = document.createElement("p");
            const status = account.health?.status || account.health_error || "وضعیت نامشخص";
            const analytics = account.health?.can_fetch_analytics === true ? "دسترسی آمار: فعال" :
              account.health?.can_fetch_analytics === false ? "دسترسی آمار: غیرفعال" : "دسترسی آمار: نامشخص";
            health.textContent = "وضعیت: " + status + " | " + analytics;
            card.append(title, subtitle, health);
            zernioAccounts.appendChild(card);
          });
        }
        zernioResult.hidden = false;
        showMessage(zernioMessage, "اتصال به Zernio موفق بود؛ اطلاعات حساب‌ها دریافت شد.", "success");
      } catch (error) {
        showMessage(zernioMessage, error.message || "خطای غیرمنتظره در اتصال Zernio.");
      } finally { setLoading(zernioButton, false); }
    });
  }
})();
