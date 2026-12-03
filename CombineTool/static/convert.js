/* Convert to Roman tab: Punjabi (Gurmukhi) / Hindi (Devanagari) text and .srt
 * files -> casual Roman. The server uses each language's saved dictionary as
 * word overrides; with "Auto" every word is handled by the language of its script. */
import { api } from "./api.js";
import { $, toast, triggerDownload } from "./ui.js";
import { initReview, loadReview } from "./review.js";

const PLACEHOLDER = "Roman text appears here.";
const EXAMPLES = {
  pa: "ਸਤਿ ਸ੍ਰੀ ਅਕਾਲ! ਤੁਸੀਂ ਕਿਵੇਂ ਹੋ? ਮੈਂ ਪੰਜਾਬ ਵਿੱਚ ਰਹਿੰਦਾ ਹਾਂ।",
  hi: "नमस्ते! आप कैसे हैं? मुझे नहीं पता कि वह कहाँ रहता है।",
};
EXAMPLES.auto = `${EXAMPLES.pa}
${EXAMPLES.hi}`;
const LANG_STORAGE_KEY = "converterLanguage";
const MAX_SRT_BYTES = 1_500_000;

let timer = null;
let latest = 0;
let srtFile = null;

function options() {
  return {
    longVowels: $("convert-long").checked,
    capitalize: $("convert-caps").checked,
    lang: $("convert-lang").value,
  };
}

function show(text) {
  const out = $("convert-out");
  out.textContent = text || PLACEHOLDER;
  out.classList.toggle("empty", !text);
}

function srtStatus(message, kind = "") {
  const element = $("convert-srt-status");
  element.textContent = message;
  element.className = "status" + (kind ? ` ${kind}` : "");
}

function showOverrides(count) {
  if (typeof count !== "number") return;
  $("convert-overrides").textContent =
    `${count.toLocaleString()} dictionary ${count === 1 ? "word is" : "words are"} in use.`;
}

/** Convert the text box now. Older replies that arrive late are ignored. */
export async function runConvert() {
  const text = $("convert-src").value;
  if (!text.trim()) {
    show("");
    $("convert-note").textContent = "";
    $("convert-status").textContent = "";
    return;
  }
  const ticket = ++latest;
  try {
    const data = await api("/api/convert", {
      method: "POST",
      body: { text, ...options() },
    });
    if (ticket !== latest) return;
    show(data.roman);
    showOverrides(data.overrides);
    $("convert-note").textContent = data.srt
      ? "Subtitle format detected: cue numbers and timestamps are kept, and capitals follow the previous text line."
      : "";
    $("convert-status").textContent = "";
  } catch (error) {
    if (ticket !== latest) return;
    $("convert-status").textContent = `Could not convert the text: ${error.message}`;
  }
}

function schedule() {
  clearTimeout(timer);
  timer = setTimeout(runConvert, 200);
}

function setSrtFile(file) {
  if (!file) return;
  if (!/\.(srt|txt)$/i.test(file.name)) {
    srtStatus("Only .srt or .txt files are supported.", "error");
    return;
  }
  if (file.size > MAX_SRT_BYTES) {
    srtStatus("That file is over 1.5 MB.", "error");
    return;
  }
  srtFile = file;
  $("hint-convert").textContent = file.name;
  $("drop-convert").classList.add("ready");
  $("convert-srt").disabled = false;
  srtStatus("Ready. Select Convert and download.");
}

async function convertSrt() {
  if (!srtFile) return;
  $("convert-srt").disabled = true;
  srtStatus("Converting…");
  try {
    const content = await srtFile.text();
    const data = await api("/api/convert/srt", {
      method: "POST",
      body: { content, ...options() },
    });
    const name = srtFile.name.replace(/\.[^.]+$/, "") + "_Roman.srt";
    triggerDownload(new Blob([data.srt], { type: "text/plain;charset=utf-8" }), name);
    srtStatus(`Done. Downloaded ${name}. Check the words below and add any spelling fixes to the dictionary.`, "ok");
    loadReview(content, srtFile.name, options(), true);
  } catch (error) {
    srtStatus(`Conversion failed: ${error.message}`, "error");
  } finally {
    $("convert-srt").disabled = false;
  }
}

export function initConverter() {
  initReview({ onAdded: runConvert });
  $("convert-review").addEventListener("click", () => {
    const text = $("convert-src").value;
    if (!text.trim()) {
      toast("Type or paste some Punjabi or Hindi text first.", "error");
      return;
    }
    loadReview(text, "the text box", options());
  });

  $("convert-src").addEventListener("input", schedule);
  $("convert-long").addEventListener("change", runConvert);
  $("convert-caps").addEventListener("change", runConvert);

  try {
    const saved = localStorage.getItem(LANG_STORAGE_KEY);
    if (saved && [...$("convert-lang").options].some((option) => option.value === saved)) {
      $("convert-lang").value = saved;
    }
  } catch {
    // Private browsing: keep the default.
  }
  $("convert-lang").addEventListener("change", () => {
    try {
      localStorage.setItem(LANG_STORAGE_KEY, $("convert-lang").value);
    } catch {
      // Not remembered; still applies now.
    }
    runConvert();
  });

  $("convert-example").addEventListener("click", () => {
    $("convert-src").value = EXAMPLES[$("convert-lang").value] || EXAMPLES.auto;
    runConvert();
    $("convert-src").focus();
  });

  $("convert-copy").addEventListener("click", async () => {
    const out = $("convert-out");
    if (out.classList.contains("empty")) return;
    try {
      await navigator.clipboard.writeText(out.textContent);
      toast("Roman text copied to the clipboard.", "ok");
    } catch {
      toast("Copy was blocked by the browser. Select the text and copy it manually.", "error");
    }
  });

  const zone = $("drop-convert");
  const input = $("convert-file");
  input.addEventListener("change", () => setSrtFile(input.files[0]));
  zone.addEventListener("dragover", (event) => {
    event.preventDefault();
    zone.classList.add("dragover");
  });
  zone.addEventListener("dragleave", () => zone.classList.remove("dragover"));
  zone.addEventListener("drop", (event) => {
    event.preventDefault();
    zone.classList.remove("dragover");
    setSrtFile(event.dataTransfer.files[0]);
  });
  $("convert-srt").addEventListener("click", convertSrt);
}
