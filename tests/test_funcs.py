"""Unit tests for the Mandelbrot maths, colouring, zoom and rendering."""

import pytest

from funcs import (
    calculate_zoom_bounds,
    compute_row_colors,
    escape_iterations,
    escape_to_color,
    next_z,
    pixel_to_complex,
    render_mandelbrot_batches,
)

VIEW = (-2.0, 1.0, -1.5, 1.5)


def test_next_z_squares_then_adds_c():
    assert next_z(1 + 2j, 3 - 1j) == 3j


@pytest.mark.parametrize("c", [0, -1, -2, 1j])
def test_points_in_the_set_never_escape(c):
    assert escape_iterations(c, 100) is None


@pytest.mark.parametrize("c, expected", [(3, 1), (1, 3), (0.5, 5)])
def test_escape_iteration_is_counted_from_one(c, expected):
    assert escape_iterations(c, 100) == expected


def test_escape_on_the_last_allowed_iteration():
    # c = 1 first exceeds 2 on iteration 3
    assert escape_iterations(1, 3) == 3
    assert escape_iterations(1, 2) is None


@pytest.mark.parametrize("max_iter", [0, -1, 10.0, "10", True])
def test_escape_iterations_rejects_invalid_limit(max_iter):
    with pytest.raises(ValueError):
        escape_iterations(0, max_iter)


@pytest.mark.parametrize(
    "x, y, expected",
    [
        (0, 0, -2 + 1.5j),
        (100, 0, 1 + 1.5j),
        (0, 50, -2 - 1.5j),
        (100, 50, 1 - 1.5j),
        (50, 25, -0.5),
    ],
)
def test_pixels_map_to_the_view(x, y, expected):
    # A non-square image would reveal swapped width and height
    assert pixel_to_complex(x, y, 101, 51, *VIEW) == pytest.approx(expected)


@pytest.mark.parametrize(
    "escape, expected",
    [(None, "#000000"), (1, "#fc0003"), (25, "#bf0040"), (100, "#0000ff")],
)
def test_escape_to_color(escape, expected):
    assert escape_to_color(escape, 100) == expected


@pytest.mark.parametrize("max_iter", [0, -1])
def test_escape_to_color_rejects_non_positive_limit(max_iter):
    with pytest.raises(ValueError):
        escape_to_color(1, max_iter)


@pytest.mark.parametrize(
    "zoom_factor, expected",
    [(2, (-0.5, 1.0, -0.5, 1.0)), (0.5, (-2.75, 3.25, -2.75, 3.25))],
)
def test_zoom_scales_the_view_around_the_centre(zoom_factor, expected):
    bounds = calculate_zoom_bounds(0.25 + 0.25j, *VIEW, zoom_factor=zoom_factor)
    assert bounds == pytest.approx(expected)


@pytest.mark.parametrize("zoom_factor", [0, -2])
def test_zoom_rejects_non_positive_factor(zoom_factor):
    with pytest.raises(ValueError):
        calculate_zoom_bounds(0, *VIEW, zoom_factor=zoom_factor)


def test_compute_row_colors():
    # The middle row covers c = -2, 0 and 2. Only c = 2 escapes, on iteration 2
    colors = compute_row_colors(1, 3, 3, 10, (-2.0, 2.0, -2.0, 2.0))
    assert colors == ["#000000", "#000000", escape_to_color(2, 10)]


class FakeRoot:
    """Stands in for tk.Tk, holding scheduled callbacks until asked."""

    def __init__(self):
        self.render_id = 0
        self.pending = []

    def after(self, _delay, callback):
        self.pending.append(callback)

    def run_next(self):
        self.pending.pop(0)()

    def run_all(self):
        while self.pending:
            self.run_next()


class FakeImage:
    """Stands in for tk.PhotoImage, recording each row that is drawn."""

    def __init__(self):
        self.rows = []

    def put(self, data, to):
        self.rows.append((to[1], data.strip("{}").split()))


def test_batches_draw_every_row_once():
    root, image = FakeRoot(), FakeImage()
    row_bounds = [None] * 7

    render_mandelbrot_batches(root, image, 5, 7, 20, VIEW, row_bounds, batch_size=3)
    assert [y for y, _ in image.rows] == [0, 1, 2]
    assert row_bounds == [VIEW] * 3 + [None] * 4

    root.run_all()
    assert [y for y, _ in image.rows] == list(range(7))
    assert row_bounds == [VIEW] * 7
    for y, colors in image.rows:
        assert colors == [
            escape_to_color(
                escape_iterations(pixel_to_complex(x, y, 5, 7, *VIEW), 20), 20
            )
            for x in range(5)
        ]


def test_new_render_cancels_the_previous_one():
    root, image = FakeRoot(), FakeImage()
    row_bounds = [None] * 4
    new_view = (-1.0, 0.0, -0.5, 0.5)

    render_mandelbrot_batches(root, image, 3, 4, 10, VIEW, row_bounds, batch_size=2)
    render_mandelbrot_batches(root, image, 3, 4, 10, new_view, row_bounds, batch_size=2)

    root.run_next()  # The outdated render's next batch
    assert [y for y, _ in image.rows] == [0, 1, 0, 1]

    root.run_all()
    assert [y for y, _ in image.rows] == [0, 1, 0, 1, 2, 3]
    assert row_bounds == [new_view] * 4


@pytest.mark.parametrize("batch_size", [0, -1, 2.5])
def test_batches_reject_invalid_batch_size(batch_size):
    with pytest.raises(ValueError):
        render_mandelbrot_batches(
            FakeRoot(), FakeImage(), 3, 3, 10, VIEW, [None] * 3, batch_size=batch_size
        )
