# Proposal

## Why

`view.show()` and `view.render()` produce a still image or a video with a fixed camera path, so a
student cannot look at a 3D system from the side they care about, or zoom into a crowded part of a
cross-section. Manim's OpenGL renderer can show a scene in a live window that the mouse turns and
zooms. A first experiment showed that FieldLab's scene almost works in it, but its labels, tick
values and text outlines break, and Manim's own interactive mode needs an IPython prompt and a real
terminal.

## What Changes

- New `view.window()`: opens the view in a live window and returns when the window is closed.
  - **3D views:** left-drag rotates the camera around the scene, middle-drag moves it, scroll
    zooms.
  - **Cross-sections:** the plane stays face-on; left-drag moves it, scroll zooms.
  - **Keys:** `r` resets the view, `q` closes the window.
  - The window shows the finished scene at once (no build-up animation), with the same bodies,
    layers, labels, title and legend as `show()`, in the same alphabet.
- An interactive prompt next to the window when the program runs in a terminal:
  - Run from a terminal (`python zadatak.py`, or VS Code's Run button), `window()` also opens an IPython prompt there. In
    it the student can compute (`s.E(...)`, `s.force_on(q3)`), change the system or add layers to
    the view, and call `refresh()` to redraw the window, keeping the camera. `exit()` closes both.
  - Run from Jupyter, it opens only the window.
  - `view.window(prompt=True/False)` overrides the automatic choice.
  - IPython stays optional. Without it the window opens alone, with a one-line hint on how to get
    the prompt.
- The Manim scene builder works with both renderers:
  - Cairo stays the renderer for `show()`, `render()` and `scene_class()`. Their output does not
    change.
  - OpenGL is used for `window()`. Names, tick values and text outlines render correctly there.
- A clear error when no window can be opened (no display, for example on a remote server or in
  WSL without a GUI), pointing to `show()` and `render()`.
- README, the install guide (Serbian Latin) and the roadmap in `docs/idea.md` describe the window.
  The package version rises to 0.3.0.dev0, so that `pip install --upgrade` picks it up.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `system-view`: adds requirements for the interactive window, its mouse and key controls, the
  terminal prompt with `refresh()`, and the error when no display is available. Existing
  requirements (preview, render, scene access) are unchanged.

## Impact

- **Code:**
  - `fieldlab/viz/view.py`: `View.window()`.
  - `fieldlab/viz/scene.py`: mobject classes chosen per renderer, labels and overlays that work
    under OpenGL.
  - New `fieldlab/viz/window.py`: the window loop, mouse handling for cross-sections, and the
    prompt thread.
- **Dependencies:**
  - Nothing new is required: the OpenGL packages (moderngl, moderngl-window, pyglet) already come
    with Manim.
  - IPython is used only when it is installed (it is already there for Jupyter users).
- **Platforms:**
  - Needs a desktop session with OpenGL 3.3, which Windows, macOS and Linux (X11 and Wayland
    through XWayland) provide.
  - Tests render through an off-screen OpenGL context, and they are skipped where none is
    available.
- **Docs:** README, `docs/instalacija.md`, `docs/idea.md` (roadmap row 2b).
- **Version:** 0.2.0.dev0 → 0.3.0.dev0.
