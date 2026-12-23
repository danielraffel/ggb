// After dark, labels the camera photo so it's clear why it isn't changing. Same rule as the app.
(() => {
  const img = document.querySelector("#ggb-image, #path-image");
  function isDark(time) { // The sun is more than 6 degrees below the horizon at the bridge
    const rad = Math.PI / 180, latitude = 37.88 * rad, n = time / 864e5 - 10957.5, g = (357.528 + 0.9856003 * n) * rad;
    const lambda = (280.46 + 0.9856474 * n + 1.915 * Math.sin(g) + 0.02 * Math.sin(2 * g)) * rad, tilt = 23.439 * rad;
    const ascension = Math.atan2(Math.cos(tilt) * Math.sin(lambda), Math.cos(lambda)), declination = Math.asin(Math.sin(tilt) * Math.sin(lambda));
    const hour = (280.46062 + 360.98564737 * n - 122.517) * rad - ascension;
    return Math.asin(Math.sin(latitude) * Math.sin(declination) + Math.cos(latitude) * Math.cos(declination) * Math.cos(hour)) / rad < -6;
  }
  const label = document.createElement("span");
  label.innerHTML = '<svg viewBox="0 0 24 24" width="11" height="11" aria-hidden="true" style="display:inline;vertical-align:-1px;margin-right:5px"><path fill="currentColor" d="M21 14.5A9.5 9.5 0 0 1 9.5 3 9.5 9.5 0 1 0 21 14.5z"/></svg>New photos at sunrise';
  label.style.cssText = `position:absolute;right:8px;bottom:${8 + parseFloat(getComputedStyle(img).marginBottom)}px;padding:4px 8px;border-radius:6px;background:rgba(0,0,0,.45);color:rgba(255,255,255,.92);font:500 12px/1.4 -apple-system,sans-serif;pointer-events:none`;
  Object.assign(img.parentElement.style, { position: "relative", display: "block" });
  img.after(label);
  const update = () => { label.hidden = !isDark(Date.now()); label.style.display = label.hidden ? "none" : "" };
  update(); setInterval(update, 60000);
})();
