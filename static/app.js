const form = document.querySelector("#search-form");
const input = document.querySelector("#username");
const button = document.querySelector("#search-button");
const message = document.querySelector("#message");
const result = document.querySelector("#result");

const numberFormat = new Intl.NumberFormat("fa-IR");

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

    document.querySelector("#avatar").src = data.profile_picture_url || "";
    document.querySelector("#profile-name").textContent = data.name || data.username;
    document.querySelector("#profile-username").textContent = "@" + data.username;
    document.querySelector("#biography").textContent = data.biography || "";
    document.querySelector("#followers").textContent = data.followers_count == null ? "—" : numberFormat.format(data.followers_count);
    document.querySelector("#following").textContent = data.follows_count == null ? "—" : numberFormat.format(data.follows_count);
    document.querySelector("#posts").textContent = data.media_count == null ? "—" : numberFormat.format(data.media_count);
    document.querySelector("#download-link").href = `/download/${encodeURIComponent(data.username)}`;
    result.hidden = false;
    result.scrollIntoView({ behavior: "smooth", block: "nearest" });
  } catch (error) {
    showMessage(error.message || "خطای غیرمنتظره‌ای رخ داد.");
  } finally {
    setLoading(false);
  }
});
