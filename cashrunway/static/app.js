const el = id => document.getElementById(id);
const form = el("simulation");
const canvas = el("chart");
const ctx = canvas.getContext("2d");
const presetButtons = Array.from(document.querySelectorAll("[data-delay]"));
const currency = new Intl.NumberFormat("en-IN", {style: "currency", currency: "INR", maximumFractionDigits: 0});
const dates = new Intl.DateTimeFormat("en-IN", {day:"numeric", month:"short", timeZone:"UTC"});
const signedNumber = new Intl.NumberFormat("en-IN", {signDisplay:"exceptZero", maximumFractionDigits:1});
const money = minor => currency.format(minor / 100);
const date = iso => dates.format(new Date(iso + "T12:00:00Z"));
const rate = (count, total) => 100 * count / total;
const percent = value => value.toFixed(1) + "%";
let report;
let generation = 0;

function row(values) {
  const tr = document.createElement("tr");
  values.forEach((value, index) => {
    const td = document.createElement(index ? "td" : "th");
    if (!index) td.scope = "row";
    td.textContent = value;
    tr.append(td);
  });
  return tr;
}

function syncPresets() {
  for (const button of presetButtons) {
    button.setAttribute("aria-pressed", String(Number(button.dataset.delay) === el("delay").valueAsNumber));
  }
}

function render(data) {
  const {typical, stress, on_time: onTime, settings} = data;
  const normalRisk = rate(typical.shortfall_trials, settings.trials);
  const stressRisk = rate(stress.shortfall_trials, settings.trials);
  el("risk").textContent = percent(stressRisk);
  el("risk-meter").value = stressRisk;
  el("risk-before").textContent = percent(normalRisk) + " typical · " + signedNumber.format(stressRisk - normalRisk) + " pp";
  el("minimum").textContent = money(stress.median_min_minor);
  el("minimum-before").textContent = "Stress median · " + money(typical.median_min_minor) + " typical";
  el("ending").textContent = money(stress.median_end_minor);
  el("ending-before").textContent = "Stress median · " + money(onTime.end_minor) + " if on time";
  el("window").textContent = date(data.start) + "–" + date(stress.weeks.at(-1).date) + " · " +
    settings.extra_delay + " extra days · " + settings.trials.toLocaleString() + " matched trials";
  el("weekly").replaceChildren(...stress.weeks.map((week, i) => row([
    date(week.date), money(onTime.weeks[i]), money(typical.weeks[i].mid), money(week.mid),
    money(week.low) + " to " + money(week.high), percent(rate(week.first_shortfalls, settings.trials)),
  ])));
  const paired = data.paired_shortfalls;
  el("paired").replaceChildren(...[
    ["Both cases", paired.both], ["Stress only", paired.stress_only],
    ["Typical only", paired.typical_only], ["Neither case", paired.neither],
  ].map(([label, count]) => row([label, count.toLocaleString(), percent(rate(count, settings.trials))])));
  el("events").replaceChildren(...data.events.map(event => row([
    date(event.date), event.label, money(event.amount_minor),
  ])));
  el("results").hidden = false;
  draw();
}

function draw() {
  if (!report || !ctx) return;
  const {width, height} = canvas.getBoundingClientRect();
  if (!width || !height) return;
  const scale = Math.min(window.devicePixelRatio || 1, 3);
  canvas.width = Math.round(width * scale);
  canvas.height = Math.round(height * scale);
  ctx.setTransform(scale, 0, 0, scale, 0, 0);
  const weeks = report.stress.weeks;
  const usual = report.typical.weeks.map(week => week.mid);
  const onTime = report.on_time.weeks;
  const left = width < 420 ? 67 : 91;
  const right = width - 12;
  const values = [0, ...onTime, ...usual, ...weeks.flatMap(week => [week.low, week.high])];
  const margin = (Math.max(...values) - Math.min(...values)) * .09 || 100;
  const upper = Math.max(...values) + margin;
  const lower = Math.min(...values) - margin;
  const top = 10;
  const bottom = height - 33;
  const x = i => left + i / (weeks.length - 1) * (right - left);
  const y = v => bottom - (v - lower) / (upper - lower) * (bottom - top);
  ctx.font = "11px system-ui";
  ctx.textBaseline = "middle";
  ctx.textAlign = "right";
  for (const value of [lower, (lower + upper) / 2, upper, 0]) {
    ctx.strokeStyle = value === 0 ? "#9a3f2c" : "#dfe6ef";
    ctx.fillStyle = value === 0 ? "#873a28" : "#546275";
    const pos = y(value);
    ctx.beginPath();
    ctx.moveTo(left, pos);
    ctx.lineTo(right, pos);
    ctx.stroke();
    ctx.fillText(money(value), left - 5, pos, left - 10);
  }
  ctx.fillStyle = "#dfe7fa";
  ctx.beginPath();
  weeks.forEach((week, i) => ctx.lineTo(x(i), y(week.high)));
  for (let i = weeks.length - 1; i >= 0; i -= 1) ctx.lineTo(x(i), y(weeks[i].low));
  ctx.closePath();
  ctx.fill();
  function line(values, color, dash=[]) {
    ctx.strokeStyle = color;
    ctx.lineWidth = 2;
    ctx.setLineDash(dash);
    ctx.beginPath();
    values.forEach((value, i) => ctx.lineTo(x(i), y(value)));
    ctx.stroke();
    ctx.setLineDash([]);
  }
  line(onTime, "#5b6779", [4,3]);
  line(usual, "#247263");
  line(weeks.map(week => week.mid), "#3659a7");
  ctx.strokeStyle = "#9a3f2c";
  ctx.lineWidth = 1;
  ctx.beginPath();
  ctx.moveTo(left, y(0));
  ctx.lineTo(right, y(0));
  ctx.stroke();
  ctx.fillStyle = "#546275";
  ctx.textAlign = "center";
  weeks.forEach((week, i) => {
    if (width >= 660 || i % 2 === 0 || i === weeks.length - 1) {
      const label = date(week.date);
      const inset = ctx.measureText(label).width / 2 + 1;
      ctx.fillText(label, Math.min(width - inset, x(i)), bottom + 14);
    }
  });
}

async function run(event) {
  event?.preventDefault();
  const token = ++generation;
  const settings = {
    opening_minor: el("opening").valueAsNumber * 100,
    extra_delay: el("delay").valueAsNumber,
    trials: el("trials").valueAsNumber,
    seed: el("seed").valueAsNumber,
  };
  const message = el("message");
  el("run").disabled = true;
  message.dataset.error = "false";
  message.textContent = "Replaying matched invoice timings…";
  try {
    const response = await fetch("/api/simulate", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify(settings)});
    const data = await response.json();
    if (token !== generation) return;
    if (!response.ok) throw new Error(data.error || "The simulation failed.");
    report = data;
    render(data);
    message.textContent = "Simulation complete.";
  } catch (error) {
    if (token !== generation) return;
    message.dataset.error = "true";
    message.textContent = error.message + (report ? " Showing the previous simulation." : "");
  } finally {
    if (token === generation) el("run").disabled = false;
  }
}

form.addEventListener("submit", run);
el("delay").addEventListener("input", syncPresets);
for (const button of presetButtons) {
  button.addEventListener("click", () => {
    el("delay").value = button.dataset.delay;
    syncPresets();
    form.requestSubmit();
  });
}
if ("ResizeObserver" in window) new ResizeObserver(draw).observe(canvas);
run();
