// Python for the page (design D2). The page ends this worker to stop a program, so nothing here
// has to be interruptible.
//
// In:  {type: "run", source}
// Out: {type: "loading", done, of}, {type: "ready", python}, {type: "failed", reason},
//      and runner.py's messages while a program runs, the last of them {type: "done"}.

const PYODIDE = "https://cdn.jsdelivr.net/pyodide/v314.0.8/full/";
const PACKAGES = ["numpy", "scipy", "sympy", "contourpy"];
// Python, its library and list of packages; the packages and mpmath; FieldLab, runner.py, site.json
const DOWNLOADS = 3 + PACKAGES.length + 1 + 3;

let runner = null;

// Counts finished downloads, so that the page can show how far it is.
let done = 0;
const plainFetch = self.fetch.bind(self);
self.fetch = async (...request) => {
  const response = await plainFetch(...request);
  if (!response.ok || !response.body) return response;
  const counted = new TransformStream({
    flush() {
      done += 1;
      postMessage({ type: "loading", done: Math.min(done, DOWNLOADS), of: DOWNLOADS });
    },
  });
  return new Response(response.body.pipeThrough(counted), response);
};

async function bytes(address) {
  const response = await self.fetch(new URL(address, import.meta.url));
  if (!response.ok) throw new Error(`${address}: ${response.status}`);
  return new Uint8Array(await response.arrayBuffer());
}

async function load() {
  const { loadPyodide } = await import(PYODIDE + "pyodide.mjs");
  const site = JSON.parse(new TextDecoder().decode(await bytes("site.json")));
  const [python, wheel, runnerSource] = await Promise.all([
    loadPyodide({ indexURL: PYODIDE, packages: PACKAGES }),
    bytes(site.wheel),
    bytes("runner.py"),
  ]);
  const folder = python.runPython("import site; site.getsitepackages()[0]");
  python.unpackArchive(wheel, "whl", { extractDir: folder });
  python.FS.writeFile(`${folder}/fieldlab_page_runner.py`, runnerSource);
  python.runPython("import importlib; importlib.invalidate_caches()");
  runner = python.pyimport("fieldlab_page_runner");
  // the parts a first program needs, so that Run answers at once
  python.runPython("import contourpy, scipy.integrate, fieldlab.viz.view");
  postMessage({ type: "ready", python: python.version });
}

self.onmessage = ({ data }) => {
  try {
    runner.run(data.source, (message) => postMessage(message));
  } catch (error) {
    // Python itself broke, for example out of memory: the page starts a new worker
    postMessage({ type: "failed", reason: String(error).slice(0, 500), crashed: true });
  }
};

// Python is compiled in over a hundred pieces. WebKit (Safari's engine) sometimes does not wake the
// worker when one of them is ready, and loading then stops for good: 8 of 240 visits in a test. Any
// timer wakes it, so one ticks while Python loads: 0 of 240.
const awake = setInterval(() => {}, 250);
load()
  .catch((error) => postMessage({ type: "failed", reason: String(error).slice(0, 500) }))
  .finally(() => clearInterval(awake));
