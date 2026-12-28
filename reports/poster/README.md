# Poster

A0 portrait, 841 x 1189 mm. For A1, print the same PDF at 71 %.

1. Change the text in `poster.html` or the sizes in `poster.css`. What is still open is marked with `class="todo"`
   and printed in yellow.
2. Run `python scripts/make_poster.py`. It uses Chrome or Edge and leaves the PDF in this folder. Git ignores it.
3. Run `pytest tests/unit/reporting/test_poster.py`, which compares the numbers with `reports/tables`.

Before paying for the print, print one A4 piece at 100 % and read it from 1.5 m away.
