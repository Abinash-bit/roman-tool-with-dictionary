/* Converter word review: list every word of a converted text or .srt file with
 * the Roman spelling the converter gave it, let the user fix spellings, and add
 * the chosen words to each language's dictionary (Punjabi or Hindi). */
import { api } from "./api.js";
import { $, ask } from "./ui.js";
import { flushSave, hasUnsavedChanges, LANGS, reloadDictionary } from "./dictionary.js";

const PAGE_SIZE = 500;
const SOURCES = { dictionary: "Dictionary", "built-in": "Built-in word", rules: "Rules" };

// {word, lang, roman, original, source, count, selected}
let words = [];
let visibleLimit = PAGE_SIZE;
let busy = false;
let fromFile = false;
let onAdded = () => {};

const known = (item) => item.source === "dictionary";
const edited = (item) => item.roman !== item.original;
const cleanRoman = (text) => text.trim().replace(/\s+/g, " ");
const plural = (n, one, many) => `${n.toLocaleString()} ${n === 1 ? one : many}`;

function status(message, kind = "") {
  const element = $("review-status");
  element.textContent = message;
  element.className = "status" + (kind ? ` ${kind}` : "");
}

/** The words that pass the search box and the "show known words" switch. */
function matches() {
  const needle = $("review-q").value.trim().toLowerCase();
  const showKnown = $("review-known").checked;
  return words.filter((item) => (showKnown || !known(item))
    && (!needle || item.word.toLowerCase().includes(needle) || item.roman.toLowerCase().includes(needle)));
}

function updateBar(list = matches()) {
  const chosen = words.filter((item) => item.selected && !known(item)).length;
  const add = $("review-add");
  add.disabled = busy || chosen === 0;
  add.textContent = chosen ? `Add ${plural(chosen, "word", "words")} to dictionary` : "Add to dictionary";

  const selectable = list.filter((item) => !known(item));
  const all = $("review-all");
  all.disabled = selectable.length === 0;
  all.checked = selectable.length > 0 && selectable.every((item) => item.selected);
  all.indeterminate = !all.checked && selectable.some((item) => item.selected);
}

function updateTitle() {
  const fresh = words.filter((item) => !known(item)).length;
  $("review-title").textContent =
    `Review words (${fresh.toLocaleString()} not in the dictionary, ${words.length.toLocaleString()} in all)`;
}

function cell(text, className = "") {
  const td = document.createElement("td");
  if (className) td.className = className;
  td.textContent = text;
  return td;
}

function row(item) {
  const tr = document.createElement("tr");
  tr.classList.toggle("known", known(item));

  const pickCell = document.createElement("td");
  const pick = document.createElement("input");
  pick.type = "checkbox";
  pick.checked = item.selected;
  pick.disabled = known(item);
  pick.setAttribute("aria-label", `Add ${item.word} to the dictionary`);
  pick.addEventListener("change", () => {
    item.selected = pick.checked;
    updateBar();
  });
  pickCell.appendChild(pick);

  const native = cell(item.word, "native");
  native.lang = item.lang;

  let roman;
  if (known(item)) {
    roman = cell(item.roman, "roman");
  } else {
    roman = document.createElement("td");
    roman.className = "roman";
    const input = document.createElement("input");
    input.value = item.roman;
    input.spellcheck = false;
    input.autocomplete = "off";
    input.classList.toggle("edited", edited(item));
    input.setAttribute("aria-label", `Roman spelling of ${item.word}`);
    input.addEventListener("input", () => {
      item.roman = input.value;
      input.classList.toggle("edited", edited(item));
      if (edited(item) && !item.selected) {
        item.selected = true;               // an edited word is meant to be added
        pick.checked = true;
      }
      updateBar();
    });
    input.addEventListener("keydown", (event) => {
      if (event.key !== "Enter") return;    // Enter: next word's spelling
      event.preventDefault();
      const inputs = [...$("review-rows").querySelectorAll("td.roman input")];
      inputs[inputs.indexOf(input) + 1]?.focus();
    });
    roman.appendChild(input);
  }

  tr.append(
    pickCell,
    native,
    roman,
    cell(LANGS[item.lang]?.name || item.lang, "lang"),
    cell(item.count.toLocaleString(), "num"),
    cell(SOURCES[item.source] || item.source, "muted"),
  );
  return tr;
}

function render() {
  const list = matches();
  const body = $("review-rows");
  const fragment = document.createDocumentFragment();
  for (const item of list.slice(0, visibleLimit)) fragment.appendChild(row(item));
  body.replaceChildren(fragment);

  const shown = Math.min(list.length, visibleLimit);
  const more = $("review-more");
  if (list.length > shown) {
    $("review-note").textContent = `Showing ${shown.toLocaleString()} of ${list.length.toLocaleString()} words.`;
    more.hidden = false;
    more.textContent = `Show ${Math.min(PAGE_SIZE, list.length - shown).toLocaleString()} more`;
  } else {
    more.hidden = true;
    $("review-note").textContent = list.length
      ? plural(list.length, "word", "words") + " listed."
      : words.length
        ? "No words to show. Every word is already in the dictionary, or none match the search."
        : "";
  }
  updateTitle();
  updateBar(list);
}

/** Build the word list for a converted text or .srt file. */
export async function loadReview(content, label, options, isFile = false) {
  if (words.some((item) => item.selected && !known(item))) {
    const ok = await ask(
      "Replace the word list?",
      ["Words you ticked or edited in the current list have not been added to the dictionary yet. They will be lost."],
      "Replace",
    );
    if (!ok) return;
  }
  $("review").hidden = false;
  status("Listing the words…");
  try {
    const data = await api("/api/convert/words", {
      method: "POST",
      body: { content, longVowels: options.longVowels, lang: options.lang },
    });
    words = (data.words || []).map((item) => ({ ...item, original: item.roman, selected: false }));
    fromFile = isFile;
    visibleLimit = PAGE_SIZE;
    $("review-q").value = "";
    $("review-source").textContent = label;
    render();
    if (!words.length) status("No Punjabi or Hindi words found.", "error");
    else if (data.truncated) status("Only the first 20,000 different words are listed.", "error");
    else status("");
    $("review").scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    status(`Could not list the words: ${error.message}`, "error");
  }
}

async function addSelected() {
  const chosen = words.filter((item) => item.selected && !known(item));
  if (!chosen.length || busy) return;
  const blank = chosen.find((item) => !cleanRoman(item.roman));
  if (blank) {
    status(`Type a Roman spelling for "${blank.word}" first.`, "error");
    return;
  }

  busy = true;
  updateBar();
  status("Adding…");
  let added = 0;
  const skipped = [];
  const languages = [];
  try {
    // The Dictionary tab may hold unsaved edits; save them so nothing is overwritten.
    await flushSave();
    if (hasUnsavedChanges()) {
      status("The Dictionary tab has changes that could not be saved. Save or reload it first.", "error");
      return;
    }
    const byLang = new Map();
    for (const item of chosen) {
      if (!byLang.has(item.lang)) byLang.set(item.lang, []);
      byLang.get(item.lang).push(item);
    }
    for (const [code, list] of byLang) {
      const data = await api(`/api/dictionary/add?lang=${encodeURIComponent(code)}`, {
        method: "POST",
        body: { entries: list.map((item) => ({ key: item.word, value: cleanRoman(item.roman) })) },
      });
      languages.push(code);
      added += data.added;
      const refused = new Set(data.skipped.map((entry) => entry.key));
      skipped.push(...data.skipped);
      for (const item of list) {
        if (refused.has(item.word)) continue;
        item.roman = item.original = cleanRoman(item.roman);
        item.source = "dictionary";
        item.selected = false;
      }
    }
  } catch (error) {
    status(`Could not add the words: ${error.message}`, "error");
  } finally {
    busy = false;
    if (languages.length) {
      await reloadDictionary(languages).catch(() => {});
      onAdded();
    }
    render();
  }
  if (!languages.length) return;

  const names = languages.map((code) => LANGS[code]?.name || code).join(" and ");
  const hint = fromFile && added ? " Select Convert and download again to get the file with these spellings." : "";
  status(`Added ${plural(added, "word", "words")} to the ${names} dictionary.${hint}`, added ? "ok" : "error");
  if (skipped.length) {
    await ask(
      `${plural(skipped.length, "word was", "words were")} not added`,
      [
        "These words were skipped. Change the Roman spelling and try again, or fix them in the Dictionary tab.",
        { heading: `Skipped (${skipped.length.toLocaleString()})`, items: skipped.map((entry) => `${entry.key} = ${entry.value} — ${entry.why}`) },
      ],
      "Close",
    );
  }
}

export function initReview(options = {}) {
  onAdded = options.onAdded || onAdded;
  $("review-q").addEventListener("input", () => {
    visibleLimit = PAGE_SIZE;
    render();
  });
  $("review-known").addEventListener("change", () => {
    visibleLimit = PAGE_SIZE;
    render();
  });
  $("review-more").addEventListener("click", () => {
    visibleLimit += PAGE_SIZE;
    render();
  });
  $("review-all").addEventListener("change", (event) => {
    for (const item of matches()) if (!known(item)) item.selected = event.target.checked;
    render();
  });
  $("review-add").addEventListener("click", addSelected);
}
