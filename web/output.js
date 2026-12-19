// What a program prints, with its warnings and errors. Results are shown as formulas (change
// formulas-online); the text that was printed stays with each of them and is what gets copied.
import katex from "./vendor/katex.js";

const GUIDE = "https://github.com/zorban/fieldlab/blob/main/docs/instalacija.md";

export const make = (tag, className, text = "") =>
  Object.assign(document.createElement(tag), { className, textContent: text });

// Text in which the guide's address is a link.
function linked(parent, text) {
  const [before, ...after] = text.split(GUIDE);
  parent.append(before);
  for (const rest of after) {
    parent.append(Object.assign(make("a", "", "uputstvo za instalaciju"), { href: GUIDE }), rest);
  }
  return parent;
}

// KaTeX's fonts for results. Asked for at once, so that the first formula does not jump and a run
// loads nothing.
const FONTS = ["KaTeX_Main", "KaTeX_Size1", "KaTeX_Size2", "KaTeX_Size3", "KaTeX_Size4"]
  .map((name) => `1em ${name}`).concat("italic 1em KaTeX_Math");

// A result as a formula, or as its text if KaTeX cannot draw it.
function formula({ text, tex }) {
  const span = make("span", "formula");
  try {
    katex.render(`\\displaystyle ${tex}`, span, { throwOnError: true, strict: false });
  } catch (error) {
    console.warn("FieldLab:", String(error));
    return text;
  }
  span.dataset.text = text;
  return span;
}

// Copies formulas as their text. The browser itself turns the rest of the selection into text, from
// a copy of it that is on the page for a moment.
function copy(event) {
  const selection = getSelection();
  if (!selection.rangeCount || selection.isCollapsed) return;
  const range = selection.getRangeAt(0);
  const common = range.commonAncestorContainer;
  const around = (common.closest ? common : common.parentElement)?.closest(".formula");
  let text = around?.dataset.text;
  if (!around) {
    const part = range.cloneContents(); // a formula that is selected in part is there too
    const formulas = part.querySelectorAll(".formula");
    if (!formulas.length) return;
    for (const one of formulas) one.replaceWith(one.dataset.text);
    const place = make("div", "copied");
    place.append(part);
    document.body.append(place);
    text = place.innerText;
    place.remove();
  }
  event.clipboardData.setData("text/plain", text);
  event.preventDefault();
}

export class Output {
  constructor(box) {
    this.box = box;
    this.waiting = []; // printed text and formulas that are not on the page yet
    for (const font of FONTS) document.fonts.load(font).catch(() => {}); // used later, or text
    document.addEventListener("copy", copy);
    let width = box.clientWidth;
    new ResizeObserver(() => {
      if (box.clientWidth === width) return;
      width = box.clientWidth;
      this.fit(box.querySelectorAll(".formula"));
    }).observe(box);
  }

  // Formulas that are wider than the output get a line of their own.
  fit(formulas) {
    for (const one of formulas) one.classList.remove("wide");
    const wide = [...formulas].filter((one) => one.offsetWidth > this.box.clientWidth);
    for (const one of wide) one.classList.add("wide");
  }

  clear() {
    this.waiting = [];
    this.box.replaceChildren();
  }

  // A piece is text or {text, tex}. A program can print faster than the page can show, so pieces
  // are shown once per frame.
  print(piece) {
    if (!this.waiting.length) requestAnimationFrame(() => this.flush());
    this.waiting.push(piece);
  }

  flush() {
    if (!this.waiting.length) return;
    const { box } = this;
    const atEnd = box.scrollTop + box.clientHeight >= box.scrollHeight - 4;
    let last = box.lastElementChild;
    if (last?.className !== "printed") box.append((last = make("pre", "printed")));
    let text = "";
    const shown = [];
    for (const piece of this.waiting) {
      const part = typeof piece === "string" ? piece : formula(piece);
      if (typeof part === "string") {
        text += part;
      } else {
        shown.push(text, part);
        text = "";
      }
    }
    last.append(...shown, text);
    this.fit(shown.filter((part) => typeof part !== "string"));
    this.waiting = [];
    if (atEnd) box.scrollTop = box.scrollHeight;
  }

  note(className, text) {
    this.add(make("p", className, text));
  }

  error({ name, message, line, text, full }) {
    const box = make("div", "error");
    const where = make("p", "");
    where.append(make("strong", "", line ? `Greška u redu ${line}` : "Greška"));
    if (text) where.append(": ", make("code", "", text));
    const report = make("details", "");
    report.append(make("summary", "", "Ceo izveštaj"), make("pre", "", full));
    box.append(where, linked(make("p", ""), message ? `${name}: ${message}` : name), report);
    this.add(box);
  }

  add(element) {
    this.flush();
    this.box.append(element);
  }
}
