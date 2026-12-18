// The page: the editor, running and stopping programs, their output, the examples and the kept
// program. Python itself is in worker.js, pictures are in picture.js.
import { makeEditor } from "./editor.js";
import { Stage } from "./picture.js";

const GUIDE = "https://github.com/zorban/fieldlab/blob/main/docs/instalacija.md";
const $ = (id) => document.getElementById(id);
const make = (tag, className, text = "") =>
  Object.assign(document.createElement(tag), { className, textContent: text });

// -- what the student wrote, kept in this browser ---------------------------------------------------
const kept = {
  read(name) {
    try {
      return localStorage.getItem(`fieldlab.${name}`);
    } catch {
      return null; // storage is turned off: the page works, but forgets
    }
  },
  write(name, value) {
    try {
      if (value === null) localStorage.removeItem(`fieldlab.${name}`);
      else localStorage.setItem(`fieldlab.${name}`, value);
    } catch { /* see above */ }
  },
};

// -- can this browser run the page ------------------------------------------------------------------
function missing() {
  if (typeof WebAssembly !== "object") return "nema WebAssembly";
  if (typeof TransformStream !== "function") return "prestar je";
  if (!document.createElement("canvas").getContext("webgl2")) return "nema WebGL 2 za 3D slike";
  return null;
}

const problem = missing();
if (problem) {
  $("missing").textContent = problem;
  $("unsupported").hidden = false;
  document.querySelector("main").hidden = true;
} else {
  start();
}

async function start() {
  // -- the picture ----------------------------------------------------------------------------------
  const stage = new Stage($("stage"), $("legend-below"), (shown) => {
    for (const button of $("controls").querySelectorAll("[aria-pressed]")) {
      button.setAttribute("aria-pressed", shown[button.dataset.do]);
    }
  });
  $("controls").addEventListener("click", ({ target }) => {
    const { do: action } = target.dataset;
    if (action === "reset") stage.reset();
    else if (action) stage.toggle(action);
  });

  function selectPicture(index) {
    stage.select(index);
    [...$("tabs").children].forEach((tab, i) => tab.setAttribute("aria-selected", i === index));
    $("help").textContent = stage.current.flat
      ? "Prevlačenje pomera presek, a točkić ili dva prsta zumiraju."
      : "Prevlačenje okreće sliku, desni taster miša je pomera, a točkić zumira. Na telefonu dva prsta pomeraju i zumiraju.";
  }

  function showPicture(view) {
    stage.add(view);
    const index = stage.pictures.length - 1;
    const tab = make("button", "", `Slika ${index + 1}`);
    tab.setAttribute("role", "tab");
    tab.addEventListener("click", () => selectPicture(index));
    $("tabs").append(tab);
    $("tabs").hidden = index === 0;
    $("empty").hidden = true;
    $("controls").hidden = $("help").hidden = false;
    selectPicture(index);
  }

  function clearPictures() {
    stage.clear();
    $("tabs").replaceChildren();
    $("tabs").hidden = $("controls").hidden = $("help").hidden = true;
    $("empty").hidden = false;
  }

  // -- the output -----------------------------------------------------------------------------------
  const output = $("output");
  let waitingText = "";

  function flush() {
    if (!waitingText) return;
    const atEnd = output.scrollTop + output.clientHeight >= output.scrollHeight - 4;
    let last = output.lastElementChild;
    if (last?.className !== "printed") output.append((last = make("pre", "printed")));
    last.append(waitingText);
    waitingText = "";
    if (atEnd) output.scrollTop = output.scrollHeight;
  }

  // A program can print faster than the page can show, so text is shown once per frame.
  function print(text) {
    if (!waitingText) requestAnimationFrame(flush);
    waitingText += text;
  }

  function note(element) {
    flush();
    output.append(element);
  }

  // Text in which the guide's address is a link.
  function linked(parent, text) {
    const [before, ...after] = text.split(GUIDE);
    parent.append(before);
    for (const rest of after) {
      parent.append(Object.assign(make("a", "", "uputstvo za instalaciju"), { href: GUIDE }), rest);
    }
    return parent;
  }

  function showError({ name, message, line, text, full }) {
    const box = make("div", "error");
    const where = make("p", "");
    where.append(make("strong", "", line ? `Greška u redu ${line}` : "Greška"));
    if (text) where.append(": ", make("code", "", text));
    const report = make("details", "");
    report.append(make("summary", "", "Ceo izveštaj"), make("pre", "", full));
    box.append(where, linked(make("p", ""), message ? `${name}: ${message}` : name), report);
    note(box);
    if (line) editor.mark(line);
  }

  // -- Python ---------------------------------------------------------------------------------------
  // state: "loading" → "ready" ⇄ "running"; "failed" when it could not be loaded
  let state = "loading";
  let worker = null;
  let runWhenReady = false;

  function say(text, { progress = null, retry = false } = {}) {
    $("status-text").textContent = text;
    $("progress").hidden = progress === null;
    if (progress !== null) $("progress").value = progress;
    $("retry").hidden = !retry;
    $("run").disabled = state === "running" || state === "failed";
    $("stop").disabled = state !== "running" && !runWhenReady;
    document.body.dataset.state = state;
  }

  const loadingText = (again) => (runWhenReady ? "Program čeka da se Python učita…"
    : again ? "Python se ponovo pokreće, to traje nekoliko sekundi…"
      : "Učitavam Python. Prvi put to traje malo duže, a program već možeš da pišeš.");

  function loadPython(again = false) {
    state = "loading";
    say(loadingText(again), { progress: 0 });
    const mine = new Worker(new URL("./worker.js", import.meta.url), { type: "module" });
    worker = mine;
    const failed = (crashed) => {
      mine.terminate();
      if (crashed) {
        note(make("p", "limit", "Python je stao, verovatno zbog nedostatka memorije."));
        loadPython(true);
        return;
      }
      state = "failed";
      runWhenReady = false;
      say("Python nije mogao da se učita. Proveri vezu sa internetom; program ti je sačuvan.",
        { retry: true });
    };
    const receive = {
      loading: ({ done, of }) => state === "loading" && say(loadingText(again), { progress: done / of }),
      ready: () => {
        state = "ready";
        say("Spremno. Pokreni program dugmetom ili sa Ctrl+Enter.");
        if (runWhenReady) run();
      },
      failed: ({ crashed, reason }) => {
        console.warn("FieldLab:", reason);
        failed(crashed);
      },
      out: ({ text }) => print(text),
      warning: ({ message, line }) =>
        note(make("p", "warning", `Upozorenje${line ? ` (red ${line})` : ""}: ${message}`)),
      limit: ({ characters }) => note(make("p", "limit",
        `Ispis je duži od ${characters.toLocaleString("sr-Latn")} znakova; ostatak nije prikazan.`)),
      view: ({ view }) => showPicture(view),
      error: showError,
      done: () => {
        flush();
        state = "ready";
        say(output.querySelector(".error") ? "Program je stao zbog greške." : "Gotovo.");
      },
    };
    // a stopped worker's last messages must not reach the next program's output
    mine.onmessage = ({ data }) => {
      if (worker !== mine) return;
      const message = typeof data === "string" ? JSON.parse(data) : data;
      receive[message.type](message);
    };
    mine.onerror = (event) => {
      event.preventDefault();
      if (worker === mine) failed(false);
    };
  }

  function run() {
    if (state === "loading") {
      runWhenReady = true;
      say(loadingText(false), { progress: $("progress").value });
      return;
    }
    if (state !== "ready") return;
    runWhenReady = false;
    waitingText = "";
    output.replaceChildren();
    clearPictures();
    editor.mark(null);
    state = "running";
    say("Program radi…");
    worker.postMessage({ type: "run", source: editor.text });
  }

  function stop() {
    if (state === "loading") { // the program was only waiting
      runWhenReady = false;
      say(loadingText(false), { progress: $("progress").value });
      return;
    }
    if (state !== "running") return;
    worker.terminate();
    note(make("p", "limit", "Program je zaustavljen."));
    loadPython(true);
  }

  // -- the program and the examples -------------------------------------------------------------------
  const programs = new Map(); // the texts this page itself offers
  const editor = makeEditor($("editor"), {
    onRun: run,
    onChange: () => kept.write("program", editor.text),
  });
  const own = (text) => text.trim() !== "" && ![...programs.values()].includes(text);

  function open(source) {
    const before = editor.text;
    if (own(before)) kept.write("own", before);
    editor.text = source;
    $("back").hidden = !kept.read("own") || kept.read("own") === source;
  }

  $("run").addEventListener("click", run);
  $("stop").addEventListener("click", stop);
  $("retry").addEventListener("click", () => location.reload());
  $("examples").addEventListener("change", ({ target }) => {
    if (programs.has(target.value)) open(programs.get(target.value));
    target.value = "";
  });
  $("back").addEventListener("click", () => open(kept.read("own")));

  const saved = kept.read("program");
  if (saved) editor.text = saved;
  loadPython();
  globalThis.fieldlab = { stage, editor }; // for the tests and the curious

  let site = { version: "", first: "", examples: [] };
  try {
    site = await (await fetch(new URL("./site.json", import.meta.url))).json();
  } catch { /* no connection: the worker says so and offers to try again */ }
  programs.set("first", site.first);
  const option = (value, text) => Object.assign(make("option", "", text), { value });
  $("examples").append(option("first", "Prvi program"));
  for (const { id, title, source } of site.examples) {
    programs.set(id, source);
    $("examples").append(option(id, title));
  }
  if (!editor.text) editor.text = site.first;
  $("back").hidden = !kept.read("own") || own(editor.text);
  $("version").textContent = site.version && `FieldLab ${site.version}.`;
}
