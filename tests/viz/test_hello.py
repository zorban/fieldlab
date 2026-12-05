"""3D hello world scene (project-setup spec: 3D hello world scene)."""

import pytest

pytestmark = [pytest.mark.viz, pytest.mark.slow]


def test_hello_renders_a_video(media_dir):
    from fieldlab.viz.hello import render_hello

    path = render_hello()
    assert path.exists()
    assert path.suffix == ".mp4"
    assert path.stat().st_size > 10_000
