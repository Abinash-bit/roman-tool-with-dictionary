import { api } from "./api.js";
import { $, ask, toast, triggerDownload } from "./ui.js";
import { commitAdd, currentLanguage, flushSave, initDictionary, planAdd } from "./dictionary.js";
import { initConverter, runConvert } from "./convert.js";

/* ================= Tabs ================= */

/** Wire a group of tabs. Arrow keys move between them. */
function tabGroup(names, onSelect = () => {}) {
  function select(name) {
    for (const tab of names) {
      const selected = tab === name;
      $(`tab-${tab}`).setAttribute("aria-selected", String(selected));
      $(`tab-${tab}`).tabIndex = selected ? 0 : -1;
      $(`panel-${tab}`).hidden = !selected;
    }
    onSelect(name);
  }
  for (const name of names) {
    const button = $(`tab-${name}`);
    button.addEventListener("click", () => select(name));
    button.addEventListener("keydown", (event) => {
      if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
      event.preventDefault();
      const step = event.key === "ArrowRight" ? 1 : -1;
      const next = names[(names.indexOf(name) + step + names.length) % names.length];
      select(next);
      $(`tab-${next}`).focus();
    });
  }
  return select;
}

const selectMain = tabGroup(["dict", "convert"], (name) => {
  if (location.hash !== `#${name}`) history.replaceState(null, "", `#${name}`);
  if (name === "convert") {
    // Save any pending dictionary edits first so the converter uses them.
    flushSave().catch(() => {}).finally(runConvert);
  }
});
const selectDictTab = tabGroup(["words", "map"]);

$("goto-dict").addEventListener("click", (event) => {
  event.preventDefault();
  selectMain("dict");
  selectDictTab("words");
});

initConverter();
selectMain(location.hash === "#convert" ? "convert" : "dict");
selectDictTab("words");
initDictionary();

/* ================= SRT word mapper ================= */

const PAGE_SIZE = 1000;
const files = { native: null, roman: null };
let mapping = {};
let jsonText = "";
let visibleLimit = PAGE_SIZE;

function mapStatus(message, kind = "") {
  const element = $("map-status");
  element.textContent = message;
  element.className = "status" + (kind ? ` ${kind}` : "");
}

function updateReady() {
  const ready = Boolean(files.native && files.roman);
  $("generate").disabled = !ready;
  mapStatus(ready ? "Ready. Select Generate mapping." : "Choose both .srt files to continue.");
}

function setFile(kind, file) {
  if (!file) return;
  if (!file.name.toLowerCase().endsWith(".srt")) {
    mapStatus("Only .srt files are supported.", "error");
    return;
  }
  files[kind] = file;
  $(`hint-${kind}`).textContent = file.name;
  $(`drop-${kind}`).classList.add("ready");
  updateReady();
}

for (const kind of ["native", "roman"]) {
  const zone = $(`drop-${kind}`);
  const input = $(`file-${kind}`);
  input.addEventListener("change", () => setFile(kind, input.files[0]));
  zone.addEventListener("dragover", (event) => {
    event.preventDefault();
    zone.classList.add("dragover");
  });
  zone.addEventListener("dragleave", () => zone.classList.remove("dragover"));
  zone.addEventListener("drop", (event) => {
    event.preventDefault();
    zone.classList.remove("dragover");
    setFile(kind, event.dataTransfer.files[0]);
  });
}

function renderMapRows(query) {
  const needle = query.trim().toLowerCase();
  const body = $("map-rows");
  body.replaceChildren();

  let matches = 0;
  let shown = 0;
  const fragment = document.createDocumentFragment();

  for (const [native, roman] of Object.entries(mapping)) {
    if (needle && !native.toLowerCase().includes(needle) && !roman.toLowerCase().includes(needle)) continue;
    matches++;
    if (shown >= visibleLimit) continue;
    const row = document.createElement("tr");
    const nativeCell = document.createElement("td");
    const romanCell = document.createElement("td");
    nativeCell.textContent = native;
    romanCell.textContent = roman;
    row.append(nativeCell, romanCell);
    fragment.appendChild(row);
    shown++;
  }
  body.appendChild(fragment);

  const note = $("map-note");
  const more = $("map-more");
  if (matches > shown) {
    note.textContent = `Showing ${shown.toLocaleString()} of ${matches.toLocaleString()} words.`;
    more.hidden = false;
    more.textContent = `Show ${Math.min(PAGE_SIZE, matches - shown).toLocaleString()} more`;
  } else {
    note.textContent = matches === 0
      ? "No words match your search."
      : `${matches.toLocaleString()} word${matches === 1 ? "" : "s"}`;
    more.hidden = true;
  }
}

const selectResultTab = tabGroup(["map-table", "map-json"]);

$("map-search").addEventListener("input", (event) => {
  visibleLimit = PAGE_SIZE;
  renderMapRows(event.target.value);
});
$("map-more").addEventListener("click", () => {
  visibleLimit += PAGE_SIZE;
  renderMapRows($("map-search").value);
});

$("generate").addEventListener("click", async () => {
  const body = new FormData();
  body.append("native_file", files.native);
  body.append("roman_file", files.roman);

  $("generate").disabled = true;
  mapStatus("Processing subtitles and mapping words…");
  try {
    const data = await api("/api/map", { method: "POST", body });
    mapping = data.mapping || {};
    jsonText = JSON.stringify(mapping, null, 2);
    const count = Number(data.count) || 0;
    $("result").hidden = false;
    $("result-title").textContent = `Mapping (${count.toLocaleString()} ${count === 1 ? "word" : "words"})`;
    $("map-json").textContent = jsonText;
    $("map-search").value = "";
    visibleLimit = PAGE_SIZE;
    renderMapRows("");
    selectResultTab("map-table");
    mapStatus(`Mapped ${count.toLocaleString()} unique word${count === 1 ? "" : "s"}.`, "ok");
  } catch (error) {
    mapStatus(error.message, "error");
  } finally {
    $("generate").disabled = false;
  }
});

$("send-dict").addEventListener("click", async () => {
  const items = Object.entries(mapping).map(([key, value]) => ({ key, value }));
  if (!items.length) {
    toast("There is nothing to add.", "error");
    return;
  }
  const plan = planAdd(items);
  if (!plan.add.length) {
    const reason = plan.skip.length === 1 ? plan.skip[0].why : "every word is already in the dictionary";
    toast(`Nothing new to add — ${reason}.`, "error");
    return;
  }
  const blocks = [
    `${plan.add.length.toLocaleString()} new ${plan.add.length === 1 ? "word" : "words"} will be added to the dictionary.`,
  ];
  if (plan.skip.length) {
    blocks.push({
      heading: `Skipped (${plan.skip.length.toLocaleString()})`,
      items: plan.skip.map((entry) => `${entry.key} — ${entry.why}`),
    });
  }
  const ok = await ask(`Add mapped words to the ${currentLanguage().name} dictionary?`, blocks, `Add ${plan.add.length.toLocaleString()}`);
  if (!ok) return;
  const added = commitAdd(plan);
  toast(`Added ${added.toLocaleString()} ${added === 1 ? "word" : "words"} to the ${currentLanguage().name} dictionary.`, "ok");
  selectDictTab("words");
});

$("map-download").addEventListener("click", () => {
  triggerDownload(new Blob([jsonText], { type: "application/json" }), "word-mapping.json");
});

$("map-copy").addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(jsonText);
    toast("Mapping JSON copied to the clipboard.", "ok");
  } catch {
    toast("Copy failed — select the text in the Raw JSON tab instead.", "error");
  }
});
