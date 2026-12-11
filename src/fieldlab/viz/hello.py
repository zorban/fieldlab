"""3D hello world: ``python -m fieldlab.viz.hello``.

Renders a short 3D scene (coordinate axes, a red positive and a blue negative charge, and a
Serbian Latin label) at low quality and prints the path of the video. It proves that Manim CE
and LaTeX work on this machine.
"""

from __future__ import annotations

import sys
from pathlib import Path

from fieldlab.viz import ManimMissingError, render_folder, require_manim

LABEL = r"Električno polje — č ć š ž đ"


def build_scene_class():
    """Return the hello world scene class (manim is imported here, not at module load)."""
    m = require_manim()
    from fieldlab.viz.tex import serbian_tex_template

    class HelloFieldLab(m.ThreeDScene):
        def construct(self):
            self.set_camera_orientation(phi=70 * m.DEGREES, theta=-45 * m.DEGREES)
            axes = m.ThreeDAxes(x_range=[-3, 3, 1], y_range=[-3, 3, 1], z_range=[-2, 2, 1],
                                x_length=6, y_length=6, z_length=4)
            labels = axes.get_axis_labels(x_label="x", y_label="y", z_label="z")

            positive = m.Sphere(radius=0.3, resolution=(16, 16)).set_color(m.RED)
            positive.move_to(axes.c2p(-1.5, 0, 0))
            negative = m.Sphere(radius=0.3, resolution=(16, 16)).set_color(m.BLUE)
            negative.move_to(axes.c2p(1.5, 0, 0))

            title = m.Tex(LABEL, tex_template=serbian_tex_template()).scale(0.8)
            title.to_corner(m.UL)
            self.add_fixed_in_frame_mobjects(title)
            self.remove(title)

            self.play(m.Create(axes), m.Write(labels), run_time=1)
            self.play(m.FadeIn(positive), m.FadeIn(negative), m.Write(title), run_time=1)
            self.begin_ambient_camera_rotation(rate=0.4)
            self.wait(2)
            self.stop_ambient_camera_rotation()

    return HelloFieldLab


def render_hello() -> Path:
    """Render the scene with the current manim config and return the video path."""
    scene = build_scene_class()()
    scene.render()
    return Path(scene.renderer.file_writer.movie_file_path)


def main() -> int:
    try:
        m = require_manim()
    except ManimMissingError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    # The video goes into media/ here, but LaTeX works where it can read the folder's name.
    with render_folder() as tmp, m.tempconfig({
        "quality": "low_quality", "verbosity": "WARNING", "progress_bar": "none",
        "tex_dir": str(tmp),
    }):
        path = render_hello()
    print(f"Video written to: {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
