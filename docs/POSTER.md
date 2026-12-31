# Poster

A2 portrait (420 x 594 mm), about 200 words. The source and the way to print it are in `reports/poster`.

It shows what the project is and its two main results. Everything else is for us to tell, or for whoever asks. A
first version had the whole study in A0 and 800 words. It was too much to present, so it stayed in the git history.

## What each part says, and what to add aloud

| Part | Says | Add if there is time |
|---|---|---|
| Header | The question, and a real year of Villaverde de Arcayos | The white line is the gauge. The blue one never saw it, and it exaggerates the first flood |
| Three steps | Similar rivers, hybrid model, warning | The physical model is SCS-CN with a soil store and baseflow. Its flow is one more input of Random Forest |
| The application | What you can do with it | This is Batea, lower and drier than all the others. Then open the app (`docs/DEMO.md`) |
| No model wins | Seven models, similar scores | Friedman test on KGE, p = 0.48. In NSE the hybrid beats the physical model in 40 of 48 catchments |
| Dry rivers | 7 of 17 fail, against 1 of 31 | In Erla it simulates four and a half times the real volume. The warning flags 15 catchments to catch 4 of the 8 |

## Figures that are not on the poster

`python scripts/make_figures.py` leaves them in `reports/figures`. They are useful for questions.

| File | Question it answers |
|---|---|
| `F1_map` | Where does it work and where not? |
| `F2_architecture` | How is the code organised? |
| `F4_validation` | How do you know that the model had not seen the river? |
| `F6_hydrograph_worst`, `F7_fdc_worst` | What does a failure look like? |
| `F8_distance` | Is it enough to look for similar catchments? (No: Spearman -0.27, p = 0.06) |
| `F9_importance` | What does the hybrid look at? (Mostly the physical model) |

## Before printing

- [x] The numbers match `reports/tables` (`tests/unit/reporting/test_poster.py`).
- [ ] Nothing left in yellow.
- [ ] Size agreed with the lecturer. The same file can be printed in A1 or A3.
- [ ] Both of us agree with the message.
