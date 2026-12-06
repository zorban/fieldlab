# Design

## Context

What exists (phase 2, archived as `2026-12-06-first-visuals`):

- `View.compute()` produces a `ComputedView`. It contains no Manim objects, and all the geometry
  is already in it.
- `viz/scene.py` is the only module that builds Mobjects. `build_scene_class(view)` returns a
  `ThreeDScene` (3D) or `Scene` (cross-section) subclass, and its `_Builder` creates the axes,
  bodies, layers, title and legend.
- `show()`, `render()` and `scene_class()` all use Manim's default Cairo renderer.

What the experiment on 2026-12-06 showed (Manim CE 0.22.1, user's three charges):

- Running the scene class under `renderer="opengl"` fails at once, because `_Builder` creates the
  Cairo `VMobject` directly and an OpenGL `VGroup` refuses it.
- With `VMobject` swapped for `OpenGLVMobject`, the scene renders, but with three defects:
  - The charge names and the tick values are missing. `_fix_orientation` registers labels with
    `add_fixed_orientation_mobjects` and then removes them from the scene, which only works with
    Cairo's camera.
  - Words look bold.
  - The camera starts from a different angle.
- Manim's `interactive_embed()` needs file output to be off (`format="none"`, `live_preview=True`).
  It also needs `config.input_file` (it watches the file to rerun), needs IPython, and fails an
  assertion when stdin is not a terminal. Under a pseudo-terminal it opened the window and the
  prompt without errors.
- Manim's main loop is simple: it renders a frame and updates the mobjects until
  `window.is_closing` or `quit_interaction`. The OpenGL window forwards mouse and key events to
  `scene.on_mouse_drag/scroll/press` and `on_key_press`.
  - Left-drag rotates the camera, right-drag moves it (pyglet's button 4), scroll zooms.
  - `r` resets the camera to `default_model_matrix`, which is the camera's state when it was
    created, not the view's starting angle.
  - `q` sets `quit_interaction`.
- moderngl, moderngl-window and pyglet are already Manim dependencies. IPython is not: it is
  present in environments that have Jupyter, and missing in FieldLab's dev environment.

See proposal.md for the motivation, and `specs/system-view/spec.md` for the required behaviour.

## Goals / Non-Goals

**Goals:**

- One scene builder for both renderers. The Cairo output of `show()`, `render()` and
  `scene_class()` must not change at all (pixel-identical images).
- A window loop owned by FieldLab rather than Manim's `interactive_embed()`. It needs no file
  watcher and no stdin terminal, and FieldLab decides whether to start a prompt.
- Behaviour that can be tested without a screen: off-screen OpenGL rendering, simulated mouse and
  key events, and a fake window for the loop.

**Non-Goals:**

- The build-up animation and the camera orbit in the window. Those belong to `render()`.
- Saving images or videos from the window, custom key bindings, or a GUI panel (Manim's dearpygui
  `enable_gui`).
- Rerunning the script when the file is saved (Manim's file watcher).
- A window for Jupyter running on another computer, or a WebGL viewer inside the notebook. Both
  lead to the "no display" error or simply nothing visible. The docs say the window needs a local
  desktop.
- Switching `show()` or `render()` to OpenGL.

## Decisions

### D1. Renderer-aware builder, chosen once per scene

`_Builder` asks once whether `config.renderer` is OpenGL and keeps a small set of helpers:

- **`_vmobject()`:** returns a `VMobject` under Cairo and an `OpenGLVMobject` under OpenGL. It
  replaces the three direct `m.VMobject(...)` and `m.ThreeDVMobject()` calls. Classes such as
  `Arrow`, `Line`, `Dot`, `Polygon`, `Circle`, `Sphere` and `ThreeDVMobject` already convert
  themselves through Manim's `ConvertToOpenGL` metaclass.
- **`_fix_orientation(*mobs)`:** under Cairo, the current camera registration (unchanged). Under
  OpenGL, `mob.fix_orientation()` on each label, which stays in the scene.
- **`_fix_in_frame(*mobs)`:** the same split for the title and legend
  (`add_fixed_in_frame_mobjects` under Cairo, `mob.fix_in_frame()` under OpenGL).
- **Camera:**
  - `set_camera_orientation(phi, theta)` is used under both renderers. ThreeDScene forwards it to
    the OpenGL camera.
  - The orbit and `begin_ambient_camera_rotation` run only under Cairo (they are only used when
    animating).
  - The builder records the camera's model matrix after it is placed. That is the "starting view"
    for `r` (D3).

The alternatives were rejected:

- A separate OpenGL scene module would duplicate about 400 lines and drift apart.
- Monkeypatching `manim.VMobject` (the experiment) leaks into user code and other scenes.

**Text weight and outlines.** Found while implementing:

- **Outlines.** Under OpenGL, a stroke drawn "behind" the fill (`background=True`) is actually
  drawn over it, and the letters disappear. With labels that face the camera, almost nothing is
  left. So under OpenGL labels have no dark outline (Cairo keeps it). Labels are drawn with depth
  testing off, after the scene, as under Cairo, and they stayed readable over field lines in the
  check images.
- **Letter weight.** The bold look comes from OpenGL's anti-aliasing margin: every fill is widened
  by 1.5 px, which is a renderer-wide uniform applied after each mobject's own. The builder marks
  text mobjects (`fieldlab_text`) and wraps that renderer instance's `render_mobject` so they are
  drawn with a 0.25 px margin. 0 matches Cairo's weight exactly, but it drops thin strokes such as
  minus signs.
- **Camera.** OpenGL measures θ from a different axis, so the builder adds 90° to keep the
  starting view equal to Cairo's.
- **Contexts.** Manim never releases its OpenGL context. Several contexts left at exit end the
  process with an X error (exit code 1), so tests and the window release each scene's context.

**Cairo is protected by a regression test.** Before the builder changes, record the hash of the
`show()` PNG for book problem 4 (3D) and for the dipole cross-section, at fixed config. The images
must stay byte-identical afterwards. Manim's Cairo output is deterministic on one machine, and the
test records its own baseline in a fixture file created as the first step of the work.

### D2. `View.window()`: configuration, scene and loop

```
view.window(prompt=None) -> None
```

1. Check `prompt` (D4) and the display (D5) before touching Manim's configuration.
2. Inside `tempconfig({...})`, create the scene class (`build_scene_class(view)`, with layers
   added without animation) and run it. The configuration is:
   - `renderer="opengl"`, `live_preview=True`, `format="none"`, `preview=False`
   - `quality="medium_quality"` (1280×720 window), `disable_caching=True`, `progress_bar="none"`,
     `verbosity="WARNING"`
3. The scene's `construct()` builds the scene (D1), then calls FieldLab's loop instead of
   `interactive_embed()`:

   ```
   while not (window.is_closing or scene.quit_interaction or state.quit):
       run queued commands (refresh, quit) on this thread
       renderer.render(scene, dt, scene.moving_mobjects); scene.update_mobjects(dt)
   ```

   This is the "else" branch of Manim's `Scene.interact`, without the file observer and without
   the stdin assertion.
4. When the loop ends:
   - stop the prompt (D4)
   - destroy the window if it is still open
   - let `tempconfig` restore the configuration, in a `try/finally`, so an error leaves nothing
     changed

`window()` returns `None`. All OpenGL work (window, context, rendering, rebuilding) runs on the
calling thread. macOS only allows windows on the main thread, and every way FieldLab is run
(script, VS Code, Jupyter kernel) calls it from the main thread.

`refresh()`, with or without a prompt, runs on the loop's thread:

- call `view.compute()` again
- remove all scene mobjects
- run the builder without camera setup
- restore the camera's current model matrix

The camera is kept, and the starting view for `r` stays the original one.

### D3. Mouse and keys

**3D views:** left-drag keeps Manim's handler, which turns the camera around the scene. Moving
and zooming are FieldLab's own, found while checking frames from the real window:

- Manim's shader places a fixed-orientation mobject at `R·c` (its own centre, rotated) but every
  other mobject at `R·(p − camera centre)`. Manim's pan (right-drag) and its zoom about the
  camera target move the camera centre, so names and tick values drifted away from the charges
  and axes they label.
- So a middle- or right-drag moves the scene's content instead (everything except the title and
  legend, by the mouse's movement turned into world coordinates), re-fixes the labels at their
  new centres, and keeps the camera centre at the origin. The offset is kept across `refresh()`
  and undone by `r`.
- Scroll scales the camera about its centre by 0.9 per notch, as in cross-sections. Manim's own
  scroll zoom changes the scale by about 0.6 % per notch, because the offset it reports is divided
  by the window height.

The scene overrides `on_key_press` for one key: `r` restores the camera as it was when the window
opened (its frame, angles and model matrix) and moves the content back, instead of Manim's
`to_default_state()`, which would reset to Manim's default angle. `q` and the close button keep
Manim's handling.

**Cross-sections:** the scene overrides `on_mouse_drag` and `on_mouse_scroll`:

- A drag with any button shifts the camera by `−d_point` in the screen plane. It never calls
  `increment_theta` or `increment_phi`, or the orbit controls, so the plane is never tilted.
  Manim reports `d_point` as a fraction of the window (from −2 to 2), so the shift is scaled by
  the camera's current width and height, and the plane follows the mouse at any zoom.
- Scroll scales the camera about the point under the mouse, by 0.9 per notch. Manim maps the
  mouse to space at the unzoomed scale, so the point is corrected for the current zoom. Labels in
  a cross-section are not fixed in orientation, so moving the camera keeps them in place.

**In both:** the title and legend are fixed in frame (D1), so they neither move nor zoom. Labels
are fixed in orientation, so they keep facing the viewer.

### D4. The prompt

**When it opens.** `prompt=None` means automatic, and the rules are checked in order:

| Condition | Prompt |
|---|---|
| Inside Jupyter (the existing `_in_jupyter()`) | no |
| `sys.stdin.isatty()` and `sys.stdout.isatty()` | yes |
| otherwise | no |

`True` and `False` override these rules. Any other value raises `InvalidInputError` before
anything opens. VS Code's Run button and its integrated terminal are ordinary terminals, so they
get the prompt. The first version left VS Code without one (`TERM_PROGRAM == "vscode"` → no),
following the user's first wording ("run from vscode … just window"). After trying it, the user
asked for the prompt there as well.

**How it runs.**

- The prompt is IPython's `InteractiveShellEmbed`, started on a daemon thread, which is the same
  technique Manim uses.
- **Namespace:** the caller's globals and locals (from the frame that called `window()`, so a
  student's `s`, `q3`, `a` are there), plus:
  - `view`: the view
  - `refresh()`: queues a refresh and waits until the loop has done it, so the next prompt line
    sees the new picture
  - `close()`: queues a quit
- **Commands in the prompt:** pure computations (`s.E(...)`, `s.force_on(q3)`) and changes to the
  view or system run on the prompt thread. The loop reads the system only inside `refresh()`, which
  runs on the loop thread while the prompt thread waits for it, so the two never touch the system
  at the same time.
- **`exit()` or Ctrl-D:** the shell returns, and the thread queues a quit.
- **Closing the window first:** the loop ends and asks the shell to stop with
  `shell.pt_app.app.exit(exception=EOFError)` (Manim's technique), then joins the thread.

**Without IPython.** When a prompt would open but `import IPython` fails, the window opens alone.
One line is printed to stderr:
`fieldlab: install IPython for a prompt next to the window: pip install ipython`.

The standard library's `code.interact` was rejected as a fallback. Its blocking `input()` cannot
be interrupted from the loop thread when the window is closed, so the program would hang until
Enter.

Manim's logger output during the session stays at WARNING, so it does not interleave with the
prompt.

### D5. No display, no OpenGL

**Before configuring Manim:** on Linux (and in WSL) without `DISPLAY` and `WAYLAND_DISPLAY`,
`window()` raises a new `DisplayError(FieldLabError, RuntimeError)`. The message names the missing
display and suggests `view.show()` or `view.render("slika.png")`.

**While creating the window:** any exception from pyglet, moderngl-window or moderngl (no OpenGL
3.3 context, for example) is re-raised as `DisplayError` with the original as the cause, and the
same suggestion.

`DisplayError` is exported from `fieldlab` and `fieldlab.errors`, with a docstring example, as the
API test requires for every public name.

### D6. Tests

Tests are marked `viz`. They also skip when no OpenGL context can be created: the conftest tries
`moderngl.create_standalone_context()` once.

- **Builder under OpenGL (off-screen):**
  - book problem 4 and a cross-section build without errors
  - every charge name and tick label is in the scene and has `is_fixed_orientation`
  - the title and legend have `is_fixed_in_frame`
  - a rendered frame (`renderer.get_frame()`) has non-black pixels where the names are
- **Cairo unchanged:** byte-identical `show()` PNGs (D1).
- **Loop with a fake window:**
  - `is_closing` becomes true after N frames, so the loop ends and `window()` returns
  - a queued `refresh` keeps the camera matrix
  - `r` after a simulated drag restores the start
  - a 3D middle- or right-drag moves the scene with the names attached, and the camera stays
  - a cross-section drag changes the camera position but not its orientation, and a scroll
    changes its scale
- **Prompt decision:** a table-driven test of D4, with `isatty`, the environment and Jupyter
  detection monkeypatched. Without IPython (import blocked), the window opens alone and the hint
  is printed.
- **Errors:** `prompt="yes"` and `DisplayError` with the display variables removed. After the
  error, `show()` still works (the configuration was restored).
- **Manual check on this machine:**
  - open the window for book problem 4 and for a cross-section
  - simulate drag, scroll and `r` from code
  - save frames with `renderer.get_frame()` and look at them
  - run the terminal prompt once in a pseudo-terminal

  The user is asked to try the real window and mouse, since an agent cannot see the screen.

### D7. Docs, roadmap and version

- **README:** a short "Interactive window" section with the controls and the prompt.
- **`docs/instalacija.md`:** "Prozor sa mišem" (Serbian Latin):
  - the controls
  - that a local desktop is needed
  - that in Jupyter only the window opens, while a terminal (VS Code's included) also gets the
    prompt
- **`docs/idea.md`:** a roadmap row "2b. Interactive window".
- **Version:** `pyproject.toml` goes to 0.3.0.dev0, and `uv.lock` is refreshed.
- **At archive:** the system-view Purpose gets "or explored in a window".

## Risks / Trade-offs

- **[Manim's OpenGL renderer is less mature, and FieldLab relies on some of its internals]** The
  internals are `renderer.render`, `window.is_closing`, `camera.model_matrix` and
  `scene.quit_interaction`. → The tests exercise each of them, so a Manim upgrade that breaks one
  fails a test rather than a student. If it becomes a problem, add an upper bound to the `viz`
  extra.
- **[No OpenGL 3.3]** This affects old Intel GPUs on Windows, virtual machines and WSL without
  WSLg. → `DisplayError` with the `show()`/`render()` suggestion. The install guide says the
  window is optional.
- **[Wayland]** pyglet runs through XWayland, which worked on this machine. Native Wayland without
  XWayland ends in `DisplayError`.
- **[Jupyter]** The cell runs until the window is closed, and the window may open behind the
  browser. → This is documented, and the docs suggest `show()` for notebooks.
- **[Frame rate with many objects]** A 3D view with 216 vector arrows and contour lines is
  redrawn every frame. → It stays at medium quality. If dragging feels slow on the test machine,
  render only when the camera or the scene changed (a dirty flag in the loop), which this loop
  allows and Manim's does not.
- **[Threads]** The prompt thread changes the system while the loop is idle. → The system is only
  read inside `refresh()`, which the prompt thread waits for (D4). Commands that call Manim
  directly from the prompt (`scene.add(...)`) are not supported and are not documented.
- **[A prompt where it is not wanted]** Any terminal gets the prompt, VS Code's included. →
  `prompt=False` turns it off, and the docs say so.

## Migration Plan

This change only adds `window()` and `DisplayError`, and leaves the existing API alone. Students
upgrade with the documented `pip install --upgrade "fieldlab[viz] @ git+…"`, which works because
the version rises. To roll back, revert the commit. Nothing persistent is written.
