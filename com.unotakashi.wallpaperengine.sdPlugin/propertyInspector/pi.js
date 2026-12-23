// Property inspector of the Wallpaper Engine Controls plugin (one page for every action).
// Every <select>/<input> with data-setting="name" (and data-default) is bound to the action's settings and saved at
// once with setSettings (the whole object); the plugin redraws the key or knob. Rows with data-for="favourite ..."
// show only for those actions.
// The lists come from the plugin:
//   sendToPlugin {"request": "describe"} -> sendToPropertyInspector {"describe": {"action", "installed", "running",
//     "folder", "monitors": [0, 1], "wallpapers": [{"key", "title", "kind", "source"}]}}
//   sendToPlugin {"request": "refresh"} reads Wallpaper Engine's files again, then answers like "describe".
// Titles come from Workshop items: they are inserted as text (textContent), never as HTML.
"use strict";

let socket = null;
let piUUID = null;
let actionUUID = null;
let settings = {};
let info = null; // the plugin's "describe" answer

function kind() {
  return info ? info.action : (actionUUID || "").split(".").pop();
}

function option(select, value, text) {
  const o = document.createElement("option");
  o.value = value;
  o.textContent = text;
  select.appendChild(o);
}

// A select with fixed first options, the listed items, and the saved value kept when it is not listed.
function fillSelect(select, fixed, items, saved) {
  select.textContent = "";
  fixed.forEach(([value, text]) => option(select, value, text));
  items.forEach(([value, text]) => option(select, value, text));
  const known = fixed.some(([v]) => v === saved) || items.some(([v]) => v === saved);
  if (saved && !known) option(select, saved, info === null ? "Saved choice" : "Saved choice (not installed)");
}

function fill() {
  const k = kind();
  const wallpapers = info ? info.wallpapers : [];
  fillSelect(
    document.getElementById("wallpaper"),
    [["", "Choose a wallpaper"]],
    wallpapers.map((w) => [w.key, w.title + (w.source === "workshop" ? "" : " (" + w.source + ")")]),
    settings.wallpaper || "",
  );
  const monitors = (info ? info.monitors : []).map((m) => [String(m), "Monitor " + (m + 1)]);
  const all = k === "current" ? [] : [["", "All monitors"]];
  const savedMonitor = settings.monitor === undefined ? (k === "current" ? "0" : "") : String(settings.monitor);
  fillSelect(document.getElementById("monitor"), all, monitors.length || k !== "current" ? monitors : [["0", "Monitor 1"]], savedMonitor);
  document.querySelectorAll("[data-setting]").forEach((el) => {
    const value = settings[el.dataset.setting];
    const fallback = el.id === "monitor" ? savedMonitor : el.dataset.default;
    el.value = value === undefined || value === "" ? fallback : value;
    if (el.tagName === "SELECT" && el.selectedIndex < 0 && el.options.length) el.selectedIndex = 0;
  });
  document.querySelectorAll("[data-for]").forEach((el) => {
    el.hidden = !el.dataset.for.split(" ").includes(k);
  });
  const status = document.getElementById("status");
  if (!info) status.textContent = "Asking the plugin...";
  else if (!info.installed) status.textContent = "Wallpaper Engine not found: set its folder";
  else if (info.running === false) status.textContent = "Wallpaper Engine is not running";
  else status.textContent = "Wallpaper Engine is running, " + wallpapers.length + " wallpapers";
}

function send(message) {
  if (socket && socket.readyState === WebSocket.OPEN) socket.send(JSON.stringify(message));
}

function saveSettings() {
  send({ event: "setSettings", context: piUUID, payload: settings });
}

function request(what) {
  send({ event: "sendToPlugin", action: actionUUID, context: piUUID, payload: { request: what } });
}

// Stream Dock calls this when the property inspector opens.
// eslint-disable-next-line no-unused-vars
function connectElgatoStreamDeckSocket(port, uuid, registerEvent, appInfo, actionInfo) {
  piUUID = uuid;
  try {
    const parsed = JSON.parse(actionInfo);
    actionUUID = parsed.action;
    settings = parsed.payload.settings || {};
  } catch (e) {
    settings = {};
  }
  fill();
  socket = new WebSocket("ws://127.0.0.1:" + port);
  socket.onopen = () => {
    send({ event: registerEvent, uuid: uuid });
    send({ event: "getSettings", context: uuid });
    request("describe");
  };
  socket.onmessage = (message) => {
    const data = JSON.parse(message.data);
    const payload = data.payload || {};
    if (data.event === "didReceiveSettings") {
      settings = payload.settings || {};
      fill();
    } else if (data.event === "sendToPropertyInspector" && payload.describe) {
      info = payload.describe;
      fill();
    }
  };
}

document.addEventListener("change", (event) => {
  const el = event.target;
  if (el.dataset && el.dataset.setting) {
    settings[el.dataset.setting] = el.value.trim();
    saveSettings();
    if (el.dataset.setting === "folder") request("refresh");
    fill();
  }
});

document.addEventListener("click", (event) => {
  if (event.target.id === "refresh") request("refresh");
});
