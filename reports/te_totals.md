# Warren vs Okonkwo: what makes our TE totals wrong (28 Nov 2026)

Owner: Sleeper ranks Tyler Warren (IND) much higher than we do. Week 12 of 2026.

## The two players
| | ours (median) | ours (mean) | Sleeper | 2026 so far: ours avg / actual avg (median) |
|---|---|---|---|---|
| Warren, Nov 25 board (matrix TE design) | 7.2 | 9.0 | 10.8 | |
| Warren, Nov 28 board (own model, TE switched 26 Nov) | 9.9 | 11.6 | 10.8 | 10.5 / 9.9 (8.4) |
| Okonkwo, Nov 25 board | 9.4 | 11.2 | 10.6 | |
| Okonkwo, Nov 28 board | 8.2 | 9.8 | 10.6 | 7.0 / 8.3 (10.0) |

- The inversion (Okonkwo over Warren) came from the matrix's TE design: a game-script layer of
  −0.9 and a negative game-script factor (−0.8) on Warren. Since TE runs on our own model (owner
  override, 26 Nov), Warren is ahead of Okonkwo, as on Sleeper.
- What's left is level: our median sits ~1.6 points under the mean by design (the median offset,
  `calib`), and Sleeper's number is a mean.

## The leads, tested rolling origin 2021–26 (`own_model_exp.py run`, `data/experiments.json`)
TE only, against the current own model on identical rows (control 0 ± 0):

| variant | pooled % (z) | 2026 % (z) | targeted (QB change) | verdict |
|---|---|---|---|---|
| `te_plain_components`: no QB-specific volume/catch rate (the TE-only QB adjustment) | −0.08% (−1.1) | −0.21% (−1.0) | +0.09% (+0.3), n 380 | dropped |
| `te_no_xpts`: drop the negatively weighted points components | −0.10% (−0.7) | −0.50% (−1.4) | | dropped |
| `te_no_xtgt`: drop expected targets instead | −0.05% (−0.4) | −0.58% (−1.6) | | dropped |
| `te_cq_components`: conditional shares + QB adjustment, as WR/RB | −0.25% (−3.0) | −0.73% (−2.4) | | dropped |

- The negative weight on component points is collinearity with expected targets (their sum is what
  counts); removing either side is worse.
- The median offset is right on average: in every bin of our projection about half the TEs score
  under it (0.51–0.56).
- Route share isn't available point-in-time for the current season (nflverse participation is
  published after the season), so it can't be tested; it stays a ceiling idea.

## Where the TE error really is: when Sleeper disagrees
Rolling origin 2021–26, graded rows. "Under ours" should be ~50%.

| Sleeper − ours | TE n | TE under ours | WR under ours | RB under ours |
|---|---|---|---|---|
| < −2 | 182 | 66% | 63% | 69% |
| 0 to 1 | 1,180 | 54% | 51% | 47% |
| 3+ | 685 | 36% | 41% | 35% |

When Sleeper is 3+ points above us, the TE median actual is 6.2 against our 5.1 (Sleeper 9.3).
Sleeper's number carries information our inputs don't have, at every position, not only TE. It is
not a TE fix: the next step is inputs that explain the gap (role news, route participation when it
exists), tested on all positions. Our TE error is still lower than Sleeper's overall (MAE 3.77 vs
3.90).
