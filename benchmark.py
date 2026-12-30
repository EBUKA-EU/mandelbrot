"""Compare the pure Python and NumPy Mandelbrot calculations.

Times the calculation of pixel colours only, not drawing them in the window.

Usage: python3 benchmark.py
"""

import time

from funcs import build_palette, compute_escape_counts, compute_row_colors

SIZE = 800
MAX_ITER = 100
BATCH_SIZE = 5  # Rows calculated per call, as in the app
REPEATS = 3

VIEWS = {
    "Initial view": (-2.0, 1.0, -1.5, 1.5),
    "Boundary detail": (-0.76, -0.74, 0.09, 0.11),
}


def pure_python(bounds):
    return [compute_row_colors(y, SIZE, SIZE, MAX_ITER, bounds) for y in range(SIZE)]


def with_numpy(bounds):
    palette = build_palette(MAX_ITER)
    rows = []
    for y in range(0, SIZE, BATCH_SIZE):
        counts = compute_escape_counts(
            y, min(y + BATCH_SIZE, SIZE), SIZE, SIZE, MAX_ITER, bounds
        )
        rows += [[palette[count] for count in row] for row in counts.tolist()]
    return rows


def best_time(function, bounds):
    """Return the fastest of several runs in seconds, and the last result."""
    times = []
    for _ in range(REPEATS):
        start = time.perf_counter()
        result = function(bounds)
        times.append(time.perf_counter() - start)
    return min(times), result


def main():
    print(f"{SIZE} x {SIZE} pixels, {MAX_ITER} iterations, best of {REPEATS} runs")
    for name, bounds in VIEWS.items():
        python_time, python_rows = best_time(pure_python, bounds)
        numpy_time, numpy_rows = best_time(with_numpy, bounds)
        print(
            f"{name}: Python {python_time:.2f} s, NumPy {numpy_time:.3f} s, "
            f"{python_time / numpy_time:.1f}x faster, "
            f"identical output: {python_rows == numpy_rows}"
        )


if __name__ == "__main__":
    main()
