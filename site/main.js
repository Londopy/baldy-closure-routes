const toast = document.querySelector(".toast");
let toastTimer;

function say(message) {
  toast.textContent = message;
  toast.classList.add("show");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => toast.classList.remove("show"), 2600);
}

function flash(btn, text) {
  const label = btn.querySelector(".label");
  if (!label) return;
  const original = label.dataset.original || label.textContent;
  label.dataset.original = original;
  label.textContent = text;
  btn.classList.add("done");
  setTimeout(() => {
    label.textContent = original;
    btn.classList.remove("done");
  }, 2000);
}

function selectText(el) {
  const range = document.createRange();
  range.selectNodeContents(el);
  const sel = window.getSelection();
  sel.removeAllRanges();
  sel.addRange(range);
}

// GoatCounter may be blocked, or throw where storage is off; counting must never change what a button does.
// no_session counts every click, and the empty referrer keeps ?ref= on the page view only
function track(name) {
  try {
    window.goatcounter?.count?.({ path: name, event: true, no_session: true, referrer: "" });
  } catch {}
}

async function copyText(text) {
  if (navigator.clipboard && window.isSecureContext) {
    await navigator.clipboard.writeText(text);
    return;
  }
  throw new Error("clipboard unavailable");
}

document.querySelectorAll("[data-copy]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const el = document.getElementById(btn.dataset.copy);
    try {
      await copyText(el.innerText.trim());
      track(btn.dataset.track);
      flash(btn, "Copied");
      say(btn.dataset.copy === "f-body" ? "Letter copied. Fill in the brackets and add a line of your own." : "Copied");
    } catch {
      selectText(el);
      say("Your browser blocked copying. The text is selected: press Ctrl+C (or Cmd+C).");
    }
  });
});

document.querySelectorAll("[data-share]").forEach((btn) => {
  btn.addEventListener("click", async () => {
    const mapUrl = new URL(btn.dataset.share, location.href).href;
    // without the query, so a ?ref= tag isn't passed on to whoever this is shared with
    const pageUrl = location.origin + location.pathname;
    if (navigator.share) {
      try {
        await navigator.share({
          title: btn.dataset.title,
          text: `${btn.dataset.title}. All maps and a comment letter: ${pageUrl}`,
          url: mapUrl,
        });
        track(btn.dataset.track);
      } catch (err) {
        if (err.name !== "AbortError") say("Sharing didn't work here. Use Download, then share the file.");
      }
      return;
    }
    try {
      await copyText(mapUrl);
      track(btn.dataset.track);
      flash(btn, "Link copied");
      say("Link to the full-size map copied");
    } catch {
      say("Couldn't copy the link. Long-press or right-click Full size to copy it.");
    }
  });
});

document.querySelectorAll("[data-open]").forEach((btn) => {
  const dialog = document.getElementById(btn.dataset.open);
  const ok = dialog.querySelector("#gps-ok");
  const gated = dialog.querySelectorAll("[data-gated]");
  const setGate = () => gated.forEach((a) => {
    a.setAttribute("aria-disabled", String(!ok.checked));
    a.tabIndex = ok.checked ? 0 : -1;
  });
  ok.addEventListener("change", setGate);
  gated.forEach((a) => a.addEventListener("click", (e) => {
    if (ok.checked) track(a.dataset.track);
    else e.preventDefault();
  }));
  dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
  btn.addEventListener("click", () => {
    ok.checked = false;
    setGate();
    dialog.showModal();
    track("gps-open");
  });
});

// the 3D map pulls a lot of terrain, so it only loads when asked for
const exploreLoad = document.getElementById("explore-load");
const mapSrc = exploreLoad.dataset.src;
let mapFrame;

function loadMap(src) {
  mapFrame = document.createElement("iframe");
  mapFrame.src = src;
  mapFrame.title = "3D map of the Mt. Baldy closure area, routes and trails";
  mapFrame.allow = "fullscreen";
  document.getElementById("explore-frame").replaceChildren(mapFrame);
}

exploreLoad.addEventListener("click", () => {
  loadMap(mapSrc);
  mapFrame.focus();
  track("explore-load");
});

// a refresh comes back to the same place, with the map open on the sheet and layers it had.
// Phones jump to the #anchor in the address on a refresh, so the place is kept here
const PLACE = "baldy-place";

function savePlace() {
  const place = { y: Math.round(scrollY) };
  try {
    // the map keeps its sheet and layers after the # of its own address
    if (mapFrame) place.map = mapFrame.contentWindow.location.hash;
  } catch {
    // the map's address cannot be read if it is ever served from another site; it then opens as new
    if (mapFrame) place.map = "#" + mapSrc.split("#")[1];
  }
  try {
    sessionStorage.setItem(PLACE, JSON.stringify(place));
  } catch {
    // storage can be blocked; a refresh then starts from the top
  }
}
addEventListener("pagehide", savePlace);
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "hidden") savePlace();
});

if (performance.getEntriesByType("navigation")[0]?.type === "reload") {
  let place = null;
  try {
    place = JSON.parse(sessionStorage.getItem(PLACE));
  } catch {
    // as above
  }
  if (place) {
    if (place.map) loadMap(mapSrc.split("#")[0] + place.map);
    history.scrollRestoration = "manual";
    // instant, as the page scrolls smoothly by default
    const back = () => scrollTo({ top: place.y, behavior: "instant" });
    back();
    addEventListener("load", back);
  }
}

const mailto = document.getElementById("mailto");
mailto.addEventListener("click", () => track("email-open"));
const to = document.getElementById("f-to").innerText.trim();
const subject = document.getElementById("f-subject").innerText.trim();
const body = document.getElementById("f-body").innerText.trim().replace(/\n/g, "\r\n");
mailto.href = `mailto:${to}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
