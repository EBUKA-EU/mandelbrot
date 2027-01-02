# Mandelbrot Explorer

[![CI](https://github.com/EBUKA-EU/mandelbrot/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/EBUKA-EU/mandelbrot/actions/workflows/ci.yml)

An interactive desktop viewer for the Mandelbrot set, built with Python, NumPy and Tkinter. Click to zoom into the fractal and the image redraws in about a second, without freezing the window.

| Initial view | After five zooms (32×) |
| --- | --- |
| ![The full Mandelbrot set in black on a red background](docs/images/initial-view.png) | ![Spirals along the edge of the set, shaded from red to blue](docs/images/zoomed-view.png) |

## Objective

The project implements the Mandelbrot set from first principles, without a fractal or plotting library. It then tackles two practical problems: calculating 640,000 pixels quickly in Python, and keeping a single-threaded GUI responsive while that happens.

## Features

- **Mouse zoom** in and out by a factor of 2, centred on the clicked point
- **Vectorised rendering** with NumPy, 15–21× faster than the pure Python version in the [benchmark](#performance)
- **Progressive drawing** that keeps the window responsive during a redraw
- **Cancellation of outdated renders** when the view changes before drawing has finished
- **Colour by escape time**, from red (fast) to blue (slow), with black for points that do not escape
- **Reset button** to return to the starting view

## Technology

- Python 3
- NumPy for the calculation
- Tkinter for the interface
- pytest for the tests

## Getting started

You need Python 3.12 or later with Tkinter, and a graphical desktop. The app and its tests have been run on Windows and on Linux (Python 3.14, NumPy 2.6 and Tk 8.6).

```bash
git clone https://github.com/EBUKA-EU/mandelbrot.git
cd mandelbrot
python3 -m venv .venv
source .venv/bin/activate        # On Windows: .venv\Scripts\activate
python -m pip install -r requirements.txt
python mandelbrot.py
```

If Python reports that `tkinter` is missing on Debian or Ubuntu, install it with `sudo apt install python3-tk`. No environment variables are needed.

## Controls

| Action | Result |
| --- | --- |
| Left-click | Zoom in 2× on the clicked point |
| Right-click | Zoom out 2× around the clicked point |
| **Reset View** | Return to the initial view |

To change the image size, iteration limit or starting view, edit the values at the top of `draw_mandelbrot()` in [mandelbrot.py](mandelbrot.py).

## How it works

Each pixel represents a complex number `c`. Starting from `z = 0`, the program repeats `z = z² + c` and counts the steps until `|z| > 2`, after which the sequence is certain to grow without limit. That count sets the colour. Points still within the limit after 100 steps are drawn in black.

**Vectorisation.** `compute_escape_counts` advances a block of pixels together using NumPy arrays, and removes each pixel from the calculation once it escapes. No further work is spent on finished pixels.

**Responsiveness.** Tkinter runs on one thread, so a long calculation would freeze the window. The renderer draws five rows at a time and uses `root.after` to return control to Tkinter between batches. Each render has an ID, and a batch stops if a newer render has started.

**Accurate clicks.** Partway through a redraw, the top of the image shows the new view and the rest still shows an earlier one. The app records which view each row was drawn with, so a click always zooms to the point the user sees.

## Performance

[benchmark.py](benchmark.py) times the colour calculation for an 800 × 800 image with 100 iterations, and confirms that both versions give identical output:

| View | Pure Python | NumPy | Speed-up |
| --- | --- | --- | --- |
| Initial view | 3.52 s | 0.227 s | 15.5× |
| Boundary detail | 7.52 s | 0.360 s | 20.9× |

These are the best of three runs in a cloud development container (AMD EPYC 7763). They exclude the time taken to draw in the window, and results will vary by machine. To run it yourself:

```bash
python benchmark.py
```

## Testing

```bash
python -m pip install -r requirements-dev.txt
python -m pytest
```

The tests cover:

- The maths, colours, zoom calculations and input validation
- The NumPy calculation, compared pixel by pixel with the pure Python reference
- Batched drawing and render cancellation
- Mouse clicks and the reset button in the real window

The window tests are skipped when no display is available. To include them on a Linux machine without one, install `xvfb` and run `xvfb-run -a python -m pytest`.

GitHub Actions runs all the tests, including the window tests, on Python 3.12 and 3.14 for every push to `main` and every pull request.

## Project structure

```text
.
├── mandelbrot.py           # Entry point: window, controls and view state
├── funcs.py                # Fractal maths, colours, zoom and rendering
├── benchmark.py            # Pure Python and NumPy speed comparison
├── tests/
│   ├── test_funcs.py       # Calculation and rendering tests
│   └── test_app.py         # Tests of the real window
├── practice/               # Early Tkinter exercises, not used by the app
├── docs/images/            # Screenshots
├── requirements.txt        # Needed to run the app
├── requirements-dev.txt    # Also needed to run the tests
└── pytest.ini              # Test configuration
```

## Known limitations

- The iteration limit is fixed at 100, so fine detail is lost as you zoom in.
- Very deep zooms become blocky as they reach the limits of 64-bit floating-point numbers. Near the centre of the initial view, this begins after about 45 zooms.
- The window is about 830 pixels tall, so the reset button may be cut off on small laptop screens.
- The app has not been tested on macOS, where older versions of Tk may not recognise right-click for zooming out.

## Future improvements

- Raise the iteration limit automatically with zoom depth
- Add a colour palette with more contrast outside the set

## License

Released under the [MIT License](LICENSE).
