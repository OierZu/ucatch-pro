# Poster

A2 portrait, 420 x 594 mm. The same PDF can be printed in A1 (141 %) or A3 (71 %) without losing quality.

1. Change the text in `poster.html` or the sizes in `poster.css`. What is still open is marked with `class="todo"`
   and printed in yellow.
2. Run `python scripts/make_poster.py`. It uses Chrome or Edge and leaves the PDF in this folder. Git ignores it.
3. Run `pytest tests/unit/reporting/test_poster.py`, which compares the numbers with `reports/tables`.

What to say in front of it is in [docs/POSTER.md](../../docs/POSTER.md).
