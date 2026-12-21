/*
 * Step 5 – Dashboard: reads the files the pipeline exports and draws the page.
 *
 *   data/summary.json  -> key numbers, skill ranking, skill pairs, regions
 *   data/history.csv   -> the trend over time
 *
 * Plain JavaScript, no libraries: every chart is built from HTML or SVG.
 */

const tooltip = document.getElementById("tooltip");
const numberFormat = new Intl.NumberFormat("sv-SE");
const dateFormat = new Intl.DateTimeFormat("sv-SE", { day: "numeric", month: "short" });

// ---------- Small helpers ----------

function el(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function showTooltip(event, html) {
  tooltip.innerHTML = html;
  tooltip.hidden = false;
  const pad = 14;
  let x = event.clientX + pad;
  let y = event.clientY + pad;
  // Keep the tooltip inside the window
  const box = tooltip.getBoundingClientRect();
  if (x + box.width > window.innerWidth - 8) x = event.clientX - box.width - pad;
  if (y + box.height > window.innerHeight - 8) y = event.clientY - box.height - pad;
  tooltip.style.left = `${x}px`;
  tooltip.style.top = `${y}px`;
}

function hideTooltip() {
  tooltip.hidden = true;
}

/** Parse a simple CSV file (no quoted commas) into a list of objects. */
function parseCsv(text) {
  const [headerLine, ...lines] = text.trim().split(/\r?\n/);
  const headers = headerLine.split(",");
  return lines.map((line) => {
    const values = line.split(",");
    return Object.fromEntries(headers.map((h, i) => [h, values[i]]));
  });
}

// ---------- Horizontal bar chart (used three times) ----------

/**
 * rows: [{ label, value, display, tip }]
 * value decides the bar length, display is the text at the end of the bar.
 */
function drawBars(container, rows) {
  container.replaceChildren();
  const max = Math.max(...rows.map((r) => r.value), 1);

  for (const row of rows) {
    const line = el("div", "bar-row");
    const track = el("div", "bar-track");
    const fill = el("div", "bar-fill");
    fill.style.width = `${(row.value / max) * 100}%`;
    track.append(fill);
    line.append(el("span", "bar-label", row.label), track, el("span", "bar-value", row.display));

    line.addEventListener("mousemove", (e) => showTooltip(e, row.tip));
    line.addEventListener("mouseleave", hideTooltip);
    container.append(line);
  }
}

// ---------- Key numbers ----------

function drawTiles(summary) {
  const top = summary.skills[0];
  const region = summary.regions[0];

  document.getElementById("updated").textContent =
    `Senast uppdaterad ${summary.updated} · uppdateras automatiskt varje morgon`;
  document.getElementById("tile-ads").textContent = numberFormat.format(summary.total_ads);

  if (top) {
    document.getElementById("tile-skill").textContent = top.skill;
    document.getElementById("tile-skill-note").textContent = `i ${top.share_pct} % av annonserna`;
  }
  document.getElementById("tile-junior").textContent = numberFormat.format(summary.junior_total ?? 0);
  document.getElementById("tile-junior-note").textContent = `av ${summary.total_ads} öppna annonser`;

  if (region) {
    document.getElementById("tile-region").textContent = region.region;
    document.getElementById("tile-region-note").textContent = `${region.ads} öppna annonser`;
  }
}

// ---------- Skill ranking with category filter ----------

function drawSkills(summary) {
  const scopeBox = document.getElementById("scope-toggle");
  const filterBox = document.getElementById("category-filters");
  const barBox = document.getElementById("skill-bars");
  const subtitle = document.getElementById("skills-sub");
  const categories = ["Alla", ...new Set(summary.skills.map((s) => s.category))];

  // The current choices; render() draws the chart from them
  const state = { scope: "all", category: "Alla" };

  function render() {
    const junior = state.scope === "junior";
    const source = junior ? (summary.junior_skills || []) : summary.skills;
    const total = junior ? summary.junior_total : summary.total_ads;

    subtitle.textContent = junior
      ? `Andel av de ${total} juniora annonserna som nämner kompetensen`
      : "Andel av öppna annonser som nämner kompetensen";

    const skills = source
      .filter((s) => state.category === "Alla" || s.category === state.category)
      .slice(0, 15);

    if (skills.length === 0) {
      barBox.replaceChildren(el("div", "empty-note", "Inga träffar för det här urvalet just nu."));
    } else {
      drawBars(barBox, skills.map((s) => ({
        label: s.skill,
        value: s.share_pct,
        display: `${s.share_pct} %`,
        tip: `<strong>${s.skill}</strong> (${s.category})<br>` +
             `${s.ads} av ${total} ${junior ? "juniora " : ""}annonser`,
      })));
    }

    for (const button of filterBox.children) {
      button.setAttribute("aria-pressed", button.dataset.category === state.category);
    }
    for (const button of scopeBox.children) {
      button.setAttribute("aria-pressed", button.dataset.scope === state.scope);
    }
  }

  for (const category of categories) {
    const button = el("button", "", category);
    button.type = "button";
    button.dataset.category = category;
    button.addEventListener("click", () => { state.category = category; render(); });
    filterBox.append(button);
  }
  for (const button of scopeBox.children) {
    button.addEventListener("click", () => { state.scope = button.dataset.scope; render(); });
  }
  render();
}

// ---------- Junior job list ----------

function drawJuniorJobs(summary) {
  const list = document.getElementById("junior-list");
  const select = document.getElementById("junior-region");
  const ads = summary.junior_ads || [];
  const regionName = (r) => r || "Okänt län";

  // Fill the region drop-down with the regions that have junior jobs
  const regions = [...new Set(ads.map((a) => regionName(a.region)))].sort((a, b) => a.localeCompare(b, "sv"));
  select.replaceChildren(new Option(`Alla (${ads.length})`, "Alla"));
  for (const region of regions) {
    const count = ads.filter((a) => regionName(a.region) === region).length;
    select.append(new Option(`${region} (${count})`, region));
  }

  function render() {
    const chosen = select.value;
    const shown = ads.filter((a) => chosen === "Alla" || regionName(a.region) === chosen);
    list.replaceChildren();

    if (shown.length === 0) {
      list.append(el("li", "empty-note", "Inga juniora annonser just nu."));
      return;
    }

    for (const ad of shown) {
      const item = el("li");
      const info = el("div");

      // textContent (not innerHTML) so text from the ads can never run as code
      const title = el("a", "job-title", ad.headline || "Utan rubrik");
      if (ad.url && ad.url.startsWith("https://")) {
        title.href = ad.url;
        title.target = "_blank";
        title.rel = "noopener";
      }
      const place = ad.municipality || regionName(ad.region);
      info.append(title, el("div", "job-meta", [ad.employer, place].filter(Boolean).join(" · ")));

      const deadline = ad.deadline ? `Sista dag ${dateFormat.format(new Date(ad.deadline))}` : "";
      item.append(info, el("span", "job-deadline", deadline));
      list.append(item);
    }

    if (summary.junior_total > ads.length && chosen === "Alla") {
      list.append(el("li", "job-more",
        `Visar de ${ads.length} senaste av ${summary.junior_total} juniora annonser.`));
    }
  }

  select.addEventListener("change", render);
  render();
}

// ---------- Skill pairs and regions ----------

function drawPairs(summary) {
  drawBars(document.getElementById("pair-bars"), summary.pairs.slice(0, 10).map((p) => ({
    label: `${p.skill_a} + ${p.skill_b}`,
    value: p.ads,
    display: String(p.ads),
    tip: `<strong>${p.skill_a} + ${p.skill_b}</strong><br>nämns tillsammans i ${p.ads} annonser`,
  })));
}

function drawRegions(summary) {
  drawBars(document.getElementById("region-bars"), summary.regions.map((r) => ({
    label: r.region === "Unknown" ? "Okänt län" : r.region,
    value: r.ads,
    display: String(r.ads),
    tip: `<strong>${r.region === "Unknown" ? "Okänt län" : r.region}</strong><br>${r.ads} av ${summary.total_ads} annonser`,
  })));
}

// ---------- Trend chart (SVG line chart) ----------

const SVG_NS = "http://www.w3.org/2000/svg";

function svg(tag, attributes = {}, text) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
}

function drawTrend(history, summary) {
  const box = document.getElementById("trend");
  box.replaceChildren();

  const dates = [...new Set(history.map((r) => r.date))].sort();
  if (dates.length < 2) {
    box.append(el("div", "empty-note",
      `Trenden visas när pipelinen har körts minst två dagar. Hittills finns data från ${dates.length} dag.`));
    return;
  }

  // The five largest skills today, in a fixed order -> fixed colours
  const topSkills = summary.skills.slice(0, 5).map((s) => s.skill);
  const series = topSkills.map((skill, i) => ({
    skill,
    color: `var(--series-${i + 1})`,
    points: dates.map((date) => {
      const row = history.find((r) => r.date === date && r.skill === skill);
      return row ? (100 * Number(row.ads)) / Number(row.total_ads) : 0;
    }),
  }));

  // Chart size follows the real width of the page, so text stays readable on phones
  const W = Math.max(300, box.clientWidth || 720);
  const H = W < 500 ? 220 : 280;
  const M = { top: 12, right: 16, bottom: 28, left: 40 };
  const maxValue = Math.max(...series.flatMap((s) => s.points));
  const tickStep = maxValue > 40 ? 20 : 10;            // round numbers on the y-axis
  const yMax = Math.max(tickStep, Math.ceil(maxValue / tickStep) * tickStep);
  const x = (i) => M.left + (i / (dates.length - 1)) * (W - M.left - M.right);
  const y = (v) => H - M.bottom - (v / yMax) * (H - M.top - M.bottom);

  const chart = svg("svg", {
    viewBox: `0 0 ${W} ${H}`,
    class: "trend-svg",
    role: "img",
    "aria-label": `Linjediagram: andel annonser per dag för ${topSkills.join(", ")}`,
  });

  // Grid lines and y-axis labels
  const grid = svg("g", { class: "grid" });
  const axis = svg("g", { class: "axis" });
  for (let v = 0; v <= yMax; v += tickStep) {
    grid.append(svg("line", { x1: M.left, x2: W - M.right, y1: y(v), y2: y(v) }));
    axis.append(svg("text", { x: M.left - 8, y: y(v) + 4, "text-anchor": "end" }, `${Math.round(v)} %`));
  }
  // x-axis labels: first, last and a few in between
  const maxLabels = Math.max(2, Math.floor(W / 110));
  const step = Math.max(1, Math.ceil(dates.length / maxLabels));
  dates.forEach((date, i) => {
    const isLast = i === dates.length - 1;
    const tooCloseToLast = !isLast && (dates.length - 1 - i) < step / 2;
    if ((i % step === 0 && !tooCloseToLast) || isLast) {
      const anchor = i === 0 ? "start" : isLast ? "end" : "middle";  // keep edge labels inside
      axis.append(svg("text", { x: x(i), y: H - 8, "text-anchor": anchor },
        dateFormat.format(new Date(date))));
    }
  });
  chart.append(grid, axis);

  // One line per skill
  for (const s of series) {
    const d = s.points.map((v, i) => `${i === 0 ? "M" : "L"}${x(i)},${y(v)}`).join(" ");
    chart.append(svg("path", { d, class: "line", stroke: s.color }));
  }

  // Crosshair + tooltip that follows the mouse
  const crosshair = svg("line", { class: "crosshair", y1: M.top, y2: H - M.bottom, visibility: "hidden" });
  const hitArea = svg("rect", { x: M.left, y: M.top, width: W - M.left - M.right,
                                height: H - M.top - M.bottom, fill: "transparent" });
  chart.append(crosshair, hitArea);

  hitArea.addEventListener("mousemove", (event) => {
    const rect = chart.getBoundingClientRect();
    const mouseX = ((event.clientX - rect.left) / rect.width) * W;
    const i = Math.round(((mouseX - M.left) / (W - M.left - M.right)) * (dates.length - 1));
    const index = Math.min(dates.length - 1, Math.max(0, i));

    crosshair.setAttribute("x1", x(index));
    crosshair.setAttribute("x2", x(index));
    crosshair.setAttribute("visibility", "visible");

    const lines = [...series]
      .sort((a, b) => b.points[index] - a.points[index])
      .map((s) => `<span class="swatch" style="background:${s.color}"></span>` +
                  `${s.skill}: ${s.points[index].toFixed(1)} %`);
    showTooltip(event, `<strong>${dates[index]}</strong><br>${lines.join("<br>")}`);
  });
  hitArea.addEventListener("mouseleave", () => {
    crosshair.setAttribute("visibility", "hidden");
    hideTooltip();
  });

  // Legend
  const legend = el("div", "legend");
  for (const s of series) {
    const item = el("span");
    const swatch = el("i");
    swatch.style.background = s.color;
    item.append(swatch, s.skill);
    legend.append(item);
  }

  box.append(chart, legend);
}

// ---------- Start ----------

async function main() {
  try {
    const [summary, historyText] = await Promise.all([
      fetch("data/summary.json").then((r) => r.json()),
      fetch("data/history.csv").then((r) => r.text()),
    ]);
    const history = parseCsv(historyText);

    drawTiles(summary);
    drawSkills(summary);
    drawJuniorJobs(summary);
    drawTrend(history, summary);
    drawPairs(summary);

    // Redraw the trend chart when the window changes size
    let resizeTimer;
    window.addEventListener("resize", () => {
      clearTimeout(resizeTimer);
      resizeTimer = setTimeout(() => drawTrend(history, summary), 150);
    });
    drawRegions(summary);
  } catch (error) {
    document.getElementById("updated").textContent =
      "Kunde inte läsa data. Öppnar du sidan som fil? Starta i så fall en lokal server (se README).";
    console.error(error);
  }
}

main();
