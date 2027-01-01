"use strict";

const get = id => document.getElementById(id);
const key = location.hash.slice(1);
const controls = ["port", "refresh", "serial", "players", "create", "code", "join", "copy", "leave", "stop-link", "quit"];
let state = null;
let pending = false;
let stopped = false;
let online = false;
let actionVersion = 0;

function setText(id, text) {
  const element = get(id);
  if (element.textContent !== text) element.textContent = text;
}

function notice(text, error = false) {
  const element = get("notice");
  setText("notice", text);
  element.classList.toggle("error", error);
}

function render() {
  if (!online || stopped || !state) {
    controls.forEach(id => { get(id).disabled = true; });
    return;
  }

  const ports = get("port");
  const choices = Array.from(ports.options).map(option => option.value);
  if (choices.length !== state.ports.length + 1 || choices.join(",") !== ["", ...state.ports].join(",")) {
    const selected = ports.value;
    ports.replaceChildren(new Option(state.ports.length ? "Select a port" : "No ports found", ""));
    state.ports.forEach(name => ports.add(new Option(name + " · " + state.port_info[name][0], name)));
    ports.value = state.ports.includes(selected) ? selected : state.ports.length === 1 ? state.ports[0] : "";
  }
  if (state.port && state.ports.includes(state.port)) ports.value = state.port;

  setText("port-hint", state.port_info[ports.value]?.[1] ||
    "Use COM/UART on an S3, original ESP32 or C3. Use native USB on an S2, C5 or C6.");
  ports.disabled = pending || state.serial_connected;
  get("refresh").disabled = pending || state.serial_connected;
  get("serial").disabled = pending || state.serial_closing || (!state.serial_connected && !ports.value);
  setText("serial", state.serial_connected ? "Close port" : "Open port");
  setText("serial-status", state.serial_status);

  const canEnter = !pending && !state.room_code && !state.room_pending && !state.link_active;
  get("players").disabled = !canEnter;
  get("create").disabled = !canEnter;
  get("code").disabled = !canEnter;
  get("join").disabled = !canEnter;
  get("joined").hidden = !state.room_code;
  get("copy").disabled = !state.room_code || pending;
  get("leave").disabled = pending || state.room_pending || state.link_active;
  get("stop-link").hidden = !state.link_active;
  get("stop-link").disabled = pending || state.link_stopping;
  get("quit").disabled = pending;
  setText("room-status", state.room_status);
  setText("room-code", state.room_code);
  setText("link-status", state.needs_fresh_room ? "Leave the room before starting a new link."
    : state.link_stopping ? "Stopping the link…" : state.link_active
    ? "Game link is active. See Activity for the handshake status."
    : "The link starts automatically when you choose an activity at the counter.");

  const activity = get("activity");
  const atBottom = activity.scrollHeight - activity.clientHeight - activity.scrollTop < 16;
  setText("activity", state.activity.join("\n"));
  if (atBottom) activity.scrollTop = activity.scrollHeight;
}

async function request(path, command) {
  const headers = {"X-Bridge-Key": key};
  const options = {headers, cache: "no-store"};
  if (command) {
    headers["Content-Type"] = "application/json";
    options.method = "POST";
    options.body = JSON.stringify(command);
  }
  const response = await fetch(path, options);
  const data = await response.json();
  if (!response.ok) throw new Error(data.error || "The bridge did not accept the request.");
  return data;
}

async function poll() {
  if (stopped) return;
  if (!pending) {
    const version = actionVersion;
    try {
      const result = await request("/api/state");
      if (!pending && !stopped && version === actionVersion) {
        state = result;
        if (!online) notice("Bridge online. Keep the Windows command window open while you play.");
        online = true;
        render();
      }
    } catch {
      if (!pending && !stopped && version === actionVersion) {
        online = false;
        notice("Bridge offline. Use Open Celio Bridge.cmd to reopen it.", true);
        render();
      }
    }
  }
  setTimeout(poll, 450);
}

async function act(action, data = {}) {
  if (!online || pending || stopped) return;
  pending = true;
  actionVersion += 1;
  render();
  try {
    state = await request("/api/action", {action, ...data});
    if (action === "quit") {
      stopped = true;
      notice("Bridge closed. You can close this tab.");
    } else {
      notice("Bridge online. Keep the Windows command window open while you play.");
    }
  } catch (error) {
    notice(error.message, true);
  } finally {
    pending = false;
    render();
  }
}

get("port").addEventListener("change", render);
get("refresh").addEventListener("click", () => act("refresh_ports"));
get("serial").addEventListener("click", () => state.serial_connected
  ? act("close_port") : act("open_port", {port: get("port").value}));
get("create").addEventListener("click", () => act("create_room", {players: Number(get("players").value)}));
get("join-form").addEventListener("submit", event => {
  event.preventDefault();
  act("join_room", {code: get("code").value.trim()});
});
get("copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(state.room_code);
    notice("Room code copied.");
  } catch {
    notice("Copy the four-digit code shown in the Celio room.");
  }
});
get("leave").addEventListener("click", () => act("leave_room"));
get("stop-link").addEventListener("click", () => act("stop_link"));
get("quit").addEventListener("click", () => act("quit"));

if (location.protocol !== "file:" && key) poll();
