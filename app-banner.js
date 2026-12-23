// A small "get the app" banner at the top of the page, on iPhones only.
// Apple's own banner works only for App Store apps. After release, delete this file and its script tags,
// and add this to each page's head instead: <meta name="apple-itunes-app" content="app-id=6746350971">
(() => {
  let closed = false;
  try { closed = localStorage.getItem("appBannerClosed") } catch {}
  if (closed || !/iPhone/.test(navigator.userAgent)) return;
  const dark = document.body.classList.contains("night-mode") || (h => h < 6 || h >= 20)(new Date().getHours());
  const banner = document.createElement("div");
  banner.setAttribute("role", "region");
  banner.setAttribute("aria-label", "iPhone app");
  banner.style.cssText = `display:flex;align-items:center;gap:10px;padding:8px 12px 8px 0;margin:${parseFloat(getComputedStyle(document.body).paddingLeft) ? "0 0 16px" : "8px 16px 0"};border-radius:12px;font:14px/1.3 -apple-system,sans-serif;text-align:left;background:${dark ? "#2a2a2a" : "#fff"};color:${dark ? "#f0f0f0" : "#111"};box-shadow:0 1px 4px rgba(0,0,0,.15)`;
  banner.innerHTML = `<button type="button" aria-label="Close" style="border:0;background:none;color:inherit;opacity:.6;font-size:20px;width:40px;height:44px;margin-right:-10px;padding:0">&times;</button>
    <img src="ggb-weather-icon.png" alt="" width="44" height="44" style="width:44px;height:44px;margin:0;border-radius:10px">
    <span style="flex:1;min-width:0"><strong style="display:block">GGB Weather</strong><span style="opacity:.7">Free iPhone app, in testing</span></span>
    <a href="app.html" style="background:#2563eb;color:#fff;font-weight:600;text-decoration:none;padding:8px 18px;border-radius:99px">Get</a>`;
  banner.querySelector("button").onclick = () => { banner.remove(); try { localStorage.setItem("appBannerClosed", "yes") } catch {} };
  document.body.prepend(banner);
})();
