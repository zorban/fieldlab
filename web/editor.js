// The program's editor: CodeMirror with Python, Ctrl+Enter, and a mark on the line of an error.
import {
  Decoration, EditorState, EditorView, Prec, StateEffect, StateField, bracketMatching,
  classHighlighter, defaultKeymap, highlightActiveLine, highlightActiveLineGutter, history,
  historyKeymap, indentOnInput, indentUnit, indentWithTab, keymap, lineNumbers, python,
  syntaxHighlighting,
} from "./vendor/codemirror.js";

const markLine = StateEffect.define(); // a line's number, or null for none

const markedLine = StateField.define({
  create: () => Decoration.none,
  update(marks, change) {
    marks = change.docChanged ? Decoration.none : marks;
    for (const effect of change.effects) {
      if (!effect.is(markLine)) continue;
      const { doc } = change.state;
      const known = effect.value >= 1 && effect.value <= doc.lines;
      marks = known
        ? Decoration.set([Decoration.line({ class: "cm-errorLine" }).range(doc.line(effect.value).from)])
        : Decoration.none;
    }
    return marks;
  },
  provide: (field) => EditorView.decorations.from(field),
});

export function makeEditor(parent, { onRun, onChange }) {
  const run = Prec.highest(keymap.of([{ key: "Mod-Enter", run: () => (onRun(), true) }]));
  const extensions = [
    run, lineNumbers(), history(), indentOnInput(), indentUnit.of("    "), bracketMatching(),
    highlightActiveLine(), highlightActiveLineGutter(), python(),
    syntaxHighlighting(classHighlighter), markedLine,
    keymap.of([...defaultKeymap, ...historyKeymap, indentWithTab]),
    EditorView.contentAttributes.of({ "aria-label": "Program", spellcheck: "false" }),
    EditorView.updateListener.of((update) => update.docChanged && onChange()),
  ];
  const view = new EditorView({ parent, state: EditorState.create({ extensions }) });
  return {
    get text() {
      return view.state.doc.toString();
    },
    set text(value) {
      view.dispatch({ changes: { from: 0, to: view.state.doc.length, insert: value } });
      view.scrollDOM.scrollTop = 0;
    },
    mark(line) {
      const effects = [markLine.of(line)];
      if (line >= 1 && line <= view.state.doc.lines) {
        effects.push(EditorView.scrollIntoView(view.state.doc.line(line).from, { y: "nearest" }));
      }
      view.dispatch({ effects });
    },
  };
}
