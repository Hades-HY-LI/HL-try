import { createHand } from "./hand.js";

const $ = (id) => document.getElementById(id);
const form = $("form"),
  seed = $("seed"),
  policy = $("policy");
const canvas = document.querySelector("canvas");
const names = Object.fromEntries([...policy.options].map((option) => [option.value, option.text]));
const notes = {
  original: "One look at the pen sets the timing of eight repeating hand poses.",
  adjusted: "The article’s second grip changes the joint angles for a thicker pen.",
  blind: "Starts at a fixed point in the loop. Ignores the camera reading.",
  height: "Uses the observed height but ignores which way the pen points.",
  mine: "Edit my_policy.py, save and run again to try your own controller.",
};
const presets = document.querySelectorAll("[data-seed]");
let hand,
  defaults,
  trial,
  frames,
  position = 0,
  playing = false,
  last = 0,
  busy = false;
let displayError = "";

function showSettings(settings) {
  for (const [key, value] of Object.entries(settings)) {
    if (form.elements.namedItem(key)) form.elements.namedItem(key).value = value;
  }
  $("policy-note").textContent = notes[policy.value];
  $("error").textContent = "";
}

function showMessage(text) {
  $("message").textContent = text;
  $("message").hidden = !text;
}

function play(value) {
  playing = value;
  last = performance.now();
  $("play").textContent = playing ? "Ⅱ" : "▶";
  $("play").setAttribute("aria-label", playing ? "Pause" : "Play");
}

function seek(seconds) {
  position = Math.min(Math.max(0, seconds), Number($("seek").max));
  const i = Math.min(Math.round(position * trial.hz), trial.turns.length - 1);
  const stride = 24 * 7;
  hand?.draw(frames.subarray(i * stride, (i + 1) * stride), trial.settings.diameter_mm / 2000);
  $("time").textContent = position.toFixed(2);
  $("live").textContent = trial.turns[i].toFixed(2) + " turns";
  $("seek").value = position;
}

function clock(now) {
  if (playing && trial) {
    const dt = Math.min(Math.max(0, now - last) / 1000, 0.1);
    seek(position + dt * Number($("speed").value));
    if (position >= Number($("seek").max)) play(false);
  }
  last = now;
  requestAnimationFrame(clock);
}
requestAnimationFrame(clock);

function eventButton(id, seconds) {
  const button = $(id);
  button.disabled = seconds === null;
  button.textContent = seconds === null ? "None" : seconds.toFixed(3) + " s";
  button.title = button.disabled ? "" : "Pause near this event";
  button.onclick = () => {
    play(false);
    seek(seconds);
  };
}

function logTrial({ summary, settings }) {
  const tbody = document.querySelector("tbody");
  const row = tbody.insertRow(0);
  const changes = [];
  if (settings.height_cm) changes.push(settings.height_cm + " cm");
  if (settings.mass_g !== 35) changes.push(settings.mass_g + " g");
  if (settings.gravity_scale !== 1) changes.push(settings.gravity_scale + "× gravity");
  if (settings.friction_scale !== 1) changes.push(settings.friction_scale + "× friction");
  for (const value of [
    summary.seed,
    settings.diameter_mm + " mm",
    names[settings.policy],
    changes.join(", ") || "Default",
    summary.turns.toFixed(2),
    summary.reason,
  ]) {
    row.insertCell().textContent = value;
  }
  row.lastChild.className = summary.passed ? "pass" : "fail";
  const load = document.createElement("button");
  load.textContent = "Load settings";
  load.onclick = () => {
    showSettings(settings);
    form.scrollIntoView({ block: "nearest" });
    $("run").focus();
  };
  row.insertCell().appendChild(load);
  if (tbody.rows.length > 12) tbody.deleteRow(-1);
  $("history").hidden = tbody.rows.length < 2;
}

async function run() {
  if (busy) return;
  const settings = Object.fromEntries(
    [...new FormData(form)].map(([k, v]) => [k, k === "policy" ? v : Number(v)]),
  );
  if (settings.height_cm !== 0 && settings.height_cm < 35) {
    $("error").textContent = "Choose 0 or a height from 35 to 65 cm.";
    return;
  }
  play(false);
  busy = true;
  $("error").textContent = "";
  showMessage("Simulating 60 seconds…");
  for (const el of [$("run"), $("play"), $("seek"), $("touch"), $("floor"), ...presets])
    el.disabled = true;
  try {
    const response = await fetch("/simulate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(settings),
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error);
    const bytes = Uint8Array.from(atob(data.frames), (c) => c.charCodeAt(0));
    frames = new Float32Array(bytes.buffer);
    trial = data;
    const s = data.summary;
    $("seek").max = (data.turns.length - 1) / data.hz;
    $("duration").textContent = $("seek").max + " s";
    $("source").textContent = s.seed + " · " + s.diameter_mm + " mm · " + names[s.policy];
    $("outcome").textContent = s.passed ? "Passed" : "Failed";
    $("outcome").title = s.reason;
    $("outcome").className = s.passed ? "pass" : "fail";
    $("turns").textContent = s.turns.toFixed(2);
    showMessage(displayError);
    logTrial(data);
    seek(0);
    play(!window.matchMedia("(prefers-reduced-motion: reduce)").matches);
  } catch (error) {
    showMessage(trial ? displayError : "No replay available");
    $("error").textContent = error.message + " Check the terminal and retry.";
  } finally {
    busy = false;
    $("run").disabled = false;
    for (const el of presets) el.disabled = false;
    if (trial) {
      $("play").disabled = $("seek").disabled = false;
      eventButton("touch", trial.summary.contact_s);
      eventButton("floor", trial.summary.floor_s);
    }
  }
}

$("help").onclick = () => document.querySelector("dialog").showModal();
$("camera").onclick = () => hand?.reset();
$("play").onclick = () => {
  if (position >= Number($("seek").max)) seek(0);
  play(!playing);
};
$("seek").oninput = () => {
  play(false);
  seek(Number($("seek").value));
};
$("new").onclick = () => {
  seed.value = Math.floor(Math.random() * 1_000_000);
};
policy.onchange = () => {
  $("policy-note").textContent = notes[policy.value];
};
form.onsubmit = (e) => {
  e.preventDefault();
  run();
};

async function init() {
  const info = await (await fetch("/init")).json();
  defaults = info.settings;
  showSettings(defaults);
  $("reset").onclick = () => showSettings(defaults);
  try {
    hand = createHand(canvas, info.meshes);
    $("camera").disabled = false;
  } catch (error) {
    displayError = error.message;
  }
  for (const button of presets)
    button.onclick = () => {
      showSettings({
        seed: Number(button.dataset.seed),
        policy: button.dataset.policy,
        diameter_mm: 17.6,
        mass_g: 35,
        height_cm: 0,
        gravity_scale: 1,
        friction_scale: 1,
      });
      document.querySelector(".lab").scrollIntoView({ block: "nearest" });
      run();
    };
  await run();
}
init().catch((error) => showMessage(error.message + ". Restart the lab and refresh the page."));
