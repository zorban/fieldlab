"""Opens the built page in a real browser (fieldlab-online design D10).

    uv run --group online playwright install chromium      # once
    uv run --group online pytest tests/online

``FIELDLAB_BROWSER`` chooses the browser: chromium (the default), chrome (the installed one),
firefox or webkit. Pyodide is downloaded once and kept in the user's cache folder.
"""

import hashlib
import importlib.util
import json
import os
import threading
import warnings
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "fieldlab-online-tests"
BROWSER = os.environ.get("FIELDLAB_BROWSER", "chromium")
READY = 120_000         # ms: Python is loaded
FINISHED = 120_000      # ms: a program has ended


def pytest_collection_modifyitems(items):
    here = [item for item in items if Path(__file__).parent in item.path.parents]
    for item in here:
        item.add_marker("online")
        if importlib.util.find_spec("playwright") is None:
            item.add_marker(pytest.mark.skip(reason="needs the online group (Playwright)"))


@pytest.fixture(scope="session")
def site(tmp_path_factory):
    """The built site's address on this computer."""
    spec = importlib.util.spec_from_file_location("online_site", ROOT / "scripts/online_site.py")
    online_site = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(online_site)
    server = online_site.server(online_site.build(tmp_path_factory.mktemp("site") / "online"))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()


# why the browser has no WebGL 2, or null when it has it
NO_WEBGL = """() => {
    const canvas = document.createElement('canvas');
    let reason = 'no reason given';
    canvas.addEventListener('webglcontextcreationerror', (e) => { reason = e.statusMessage; });
    return canvas.getContext('webgl2') ? null : reason;
}"""


def launch(kind, options, tries=3):
    """Start the browser, again if it came without WebGL.

    On GitHub's computers, which have no graphics card, Firefox sometimes does. This looks at an
    empty tab, so it cannot hide a fault of the page.
    """
    for left in reversed(range(tries)):
        started = kind.launch(**options)
        tab = started.new_page()
        reason = tab.evaluate(NO_WEBGL)
        tab.close()
        if reason is None or not left:
            return started      # without it, the first test ends the run with the page's message
        warnings.warn(f"{BROWSER} started without WebGL 2 ({reason}); starting it again",
                      stacklevel=2)
        started.close()


@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import Error, sync_playwright

    with sync_playwright() as p:
        kind = p.chromium if BROWSER in ("chromium", "chrome") else getattr(p, BROWSER)
        # without a graphics card, Chromium draws WebGL on the processor only when told to
        options = {"args": ["--enable-unsafe-swiftshader"]} if kind is p.chromium else {}
        if BROWSER == "chrome":
            options["channel"] = "chrome"
        try:
            started = launch(kind, options)
        except Error as err:
            if os.environ.get("CI"):
                raise
            pytest.skip(f"{BROWSER} cannot start: {str(err).splitlines()[0]}")
        yield started
        started.close()


def from_cache(route):
    """Answer a request for Pyodide from the disk, after downloading it once."""
    kept = CACHE / hashlib.sha256(route.request.url.encode()).hexdigest()
    if not kept.with_suffix(".json").exists():
        response = route.fetch()
        if not response.ok:
            return route.fulfill(response=response)
        CACHE.mkdir(parents=True, exist_ok=True)
        kept.write_bytes(response.body())
        headers = {k: v for k, v in response.headers.items()
                   if k in ("content-type", "access-control-allow-origin",
                            "cross-origin-resource-policy")}
        kept.with_suffix(".json").write_text(json.dumps(headers))
    return route.fulfill(body=kept.read_bytes(),
                         headers=json.loads(kept.with_suffix(".json").read_text()))


class Page:
    """The page as a student uses it."""

    def __init__(self, context, address):
        self.context, self.address = context, address
        self.requests, self.problems = [], []
        self.open()

    def open(self):
        self.tab = self.context.new_page()
        self.tab.on("request", lambda r: self.requests.append(r))
        self.tab.on("pageerror", lambda e: self.problems.append(str(e)))
        self.tab.on("console", lambda m: self.problems.append(m.text) if m.type == "error" else 0)
        self.tab.goto(self.address)

    def state(self, *names, timeout=READY):
        wanted = ", ".join(f'body[data-state="{n}"]' for n in names)
        self.tab.wait_for_selector(f"{wanted}, #unsupported:not([hidden])", timeout=timeout)
        if self.tab.is_visible("#unsupported"):     # at once, not after every test's time limit
            pytest.exit(f"{BROWSER}: {self.tab.inner_text('#unsupported')}", returncode=1)

    def write(self, source):
        self.tab.evaluate("text => { fieldlab.editor.text = text }", source)

    @property
    def program(self):
        return self.tab.evaluate("() => fieldlab.editor.text")

    def start(self, source=None):
        if source is not None:
            self.write(source)
        self.tab.click("#run")

    def run(self, source=None):
        """Run a program to its end and return what the output shows."""
        self.state("ready")
        self.start(source)
        self.state("ready", timeout=FINISHED)
        return self.output

    @property
    def output(self):
        """What the output shows, with each formula as the text that the program printed."""
        return self.tab.evaluate("""() => {
            const formulas = [...document.querySelectorAll('#output .formula')];
            const texts = formulas.map(one => document.createTextNode(one.dataset.text));
            formulas.forEach((one, i) => one.replaceWith(texts[i]));
            const text = document.querySelector('#output').innerText;
            texts.forEach((one, i) => one.replaceWith(formulas[i]));
            return text;
        }""")

    @property
    def picture(self):
        """The shown picture's camera and visible labels, after it has been drawn."""
        self.frames()
        return self.tab.evaluate("() => fieldlab.stage.state()")

    def frames(self):
        self.tab.evaluate("() => new Promise(done => requestAnimationFrame(() => "
                          "requestAnimationFrame(() => requestAnimationFrame(done))))")

    def drag(self, dx, dy, button="left"):
        box = self.tab.locator("#stage").bounding_box()
        x, y = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        self.tab.mouse.move(x, y)
        self.tab.mouse.down(button=button)
        self.tab.mouse.move(x + dx, y + dy, steps=5)
        self.tab.mouse.up(button=button)


@pytest.fixture(scope="session")
def new_page(browser, site):
    """Opens the page in a browser of its own, without anything kept from before."""
    contexts = []

    def open_page(pyodide=from_cache, **options):
        context = browser.new_context(**{"viewport": {"width": 1400, "height": 900}, **options})
        context.route("https://cdn.jsdelivr.net/**", pyodide)
        contexts.append(context)
        return Page(context, site)

    yield open_page
    for context in contexts:
        context.close()


@pytest.fixture(scope="module")
def shared(new_page):
    return new_page()


@pytest.fixture
def page(shared):
    """A page with Python ready, shared by a module's tests, which must log no errors."""
    shared.state("ready")
    shared.problems.clear()
    yield shared
    assert shared.problems == []
