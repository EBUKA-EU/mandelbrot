"""Tests of the real window. Skipped when no display is available."""

import os
import tkinter as tk

import pytest

import mandelbrot
from funcs import pixel_to_complex

SIZE = 800
INITIAL_VIEW = (-2.0, 1.0, -1.5, 1.5)


@pytest.fixture
def run_app(monkeypatch):
    """Return a function that runs the app with scripted user actions.

    The script receives the canvas, the reset button and a list of the views
    rendered so far. It runs in place of Tkinter's main loop.
    """
    try:
        tk.Tk().destroy()
    except tk.TclError as error:
        # GitHub Actions sets CI. Skipping there would hide that nothing was tested
        if os.environ.get("CI"):
            raise
        pytest.skip(f"no display available: {error}")

    views = []
    render = mandelbrot.render_mandelbrot_batches

    def recording_render(root, image, width, height, max_iter, bounds, *args):
        views.append(bounds)
        render(root, image, width, height, max_iter, bounds, *args)

    monkeypatch.setattr(mandelbrot, "render_mandelbrot_batches", recording_render)

    def run(script):
        errors = []

        def scripted_mainloop(root, _n=0):
            root.report_callback_exception = lambda *error: errors.append(error[1])
            try:
                root.update()  # Show the window so that it receives clicks
                widgets = {type(w): w for w in root.winfo_children()}
                script(widgets[tk.Canvas], widgets[tk.Button], views)
            finally:
                root.destroy()

        monkeypatch.setattr(tk.Misc, "mainloop", scripted_mainloop)
        mandelbrot.draw_mandelbrot()
        assert errors == []

    return run


def centre(view):
    real_min, real_max, imag_min, imag_max = view
    return complex((real_min + real_max) / 2, (imag_min + imag_max) / 2)


def width(view):
    return view[1] - view[0]


def point(x, y, view):
    return pytest.approx(pixel_to_complex(x, y, SIZE, SIZE, *view))


@pytest.mark.parametrize("button, expected_width", [(1, 1.5), (3, 6.0)])
def test_click_zooms_around_the_clicked_point(run_app, button, expected_width):
    def script(canvas, _reset, views):
        canvas.event_generate(f"<Button-{button}>", x=200, y=400)
        assert len(views) == 2
        assert centre(views[-1]) == point(200, 400, INITIAL_VIEW)
        assert width(views[-1]) == pytest.approx(expected_width)

    run_app(script)


@pytest.mark.parametrize("button, expected_width", [(1, 0.75), (3, 3.0)])
def test_click_during_redraw_uses_the_view_on_screen(run_app, button, expected_width):
    def script(canvas, _reset, views):
        canvas.event_generate("<Button-1>", x=200, y=400)
        # Only the top rows are redrawn, so row 700 still shows the first view
        canvas.event_generate(f"<Button-{button}>", x=600, y=700)
        assert len(views) == 3
        assert centre(views[-1]) == point(600, 700, INITIAL_VIEW)
        assert width(views[-1]) == pytest.approx(expected_width)

        # Row 0 has already been redrawn with the latest view
        canvas.event_generate("<Button-1>", x=300, y=0)
        assert centre(views[-1]) == point(300, 0, views[-2])

    run_app(script)


def test_reset_restores_the_initial_view(run_app):
    def script(canvas, reset, views):
        canvas.event_generate("<Button-1>", x=200, y=400)
        reset.invoke()
        assert views[-1] == INITIAL_VIEW

    run_app(script)


def test_clicks_in_the_corners_are_inside_the_image(run_app):
    def script(canvas, _reset, views):
        assert (canvas.winfo_width(), canvas.winfo_height()) == (SIZE, SIZE)
        canvas.event_generate("<Button-1>", x=SIZE - 1, y=SIZE - 1)
        assert centre(views[-1]) == point(SIZE - 1, SIZE - 1, INITIAL_VIEW)

    run_app(script)


def test_window_fits_its_contents(run_app):
    def script(canvas, reset, _views):
        window = canvas.winfo_toplevel()
        assert window.winfo_width() == SIZE
        assert window.winfo_height() == SIZE + reset.winfo_height()

    run_app(script)
