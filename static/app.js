const form = document.querySelector("#search-form");
const input = document.querySelector("#username");
const button = document.querySelector("#search-button");
const message = document.querySelector("#message");
const result = document.querySelector("#result");
const avatar = document.querySelector("#avatar");
const downloadLink = document.querySelector("#download-link");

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
    const response = await fetch(`/api/profile/${encodeURIComponent(username)}`);
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "جستجو ناموفق بود.");

    avatar.src = data.profile_picture_url;
    avatar.alt = `عکس پروفایل @${data.username}`;
    document.querySelector("#profile-username").textContent = "@" + data.username;
    downloadLink.href = `/download/${encodeURIComponent(data.username)}`;
    result.hidden = false;
    result.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (error) {
    showMessage(error.message || "خطای غیرمنتظره‌ای رخ داد.");
  } finally {
    setLoading(false);
  }
});
