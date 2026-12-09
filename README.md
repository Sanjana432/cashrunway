# CashRunway

CashRunway compares the cash position of a fictional print studio under different invoice payment timelines. It tracks daily closing cash, the chance of a shortfall during the eight-week window, and the first week in which each simulated shortfall occurs.

## Run locally

Use Python 3.11 or later from this repository. The application uses the standard library.

```console
python -m cashrunway serve
python -m cashrunway simulate --opening-cash 280000 --extra-delay 7 --trials 500 --seed 42
python -m unittest discover -s tests -v
```

Open [the simulator](http://127.0.0.1:8163/). At the opening balance of ₹2,80,000, the shop ends with ₹50,000 if every invoice arrives on time. With seed 42 and 500 trials, typical delays cause 112 runs to close below zero at least once. Adding seven days to each sampled receipt moves that count to 479. Select **No extra delay** to verify that both stochastic scenarios agree. Open **View weekly data** to see when first shortfalls occur and **View scheduled invoices and expenses** to inspect the source schedule.

## Model

- The fixture uses eight calendar weeks from January 4, 2027, with nine invoices and twelve expenses. Amounts are stored and added in integer paise. Same-day cash flows net before measuring the closing balance. Payments after the horizon affect neither the curves nor the ending balance.
- The on-time reference puts every invoice on its due date. The typical scenario samples invoice delays independently at 0, 3, 7, and 14 days with probabilities of 50%, 27%, 16%, and 7%. The stress scenario adds a constant delay to the same draws. Expenses fall on their scheduled dates in all cases. Dates use calendar days, including weekends.
- P10, median, and P90 use nearest rank across the trial balances at each week’s end. The shaded chart is a pointwise percentile range. A first shortfall belongs to the first week in which daily closing cash is strictly negative. The table divides first-shortfall counts by all trials, so those weekly percentages add to the period’s overall rate before display rounding.
- The report models projected cash gaps and permits negative balances. It assumes fixed expenses, full eventual invoice payment, and independent customer delays. The sample is synthetic. It does not model borrowing, credit terms, payment defaults, intraday overdrafts, or live accounts.

## Interview walkthrough

Use the equal-seed comparison to explain reproducibility and common random draws. Then test a different seed or a larger trial count to inspect simulation noise. Explain why a business that ends the window with positive cash can still fall short before payroll. To extend the model, calibrate delay distributions on older anonymized data and evaluate whether the model’s daily cash ranges cover later observed balances.

[Engineering walkthrough](ENGINEERING.md) covers a reproducible comparison, the expected evidence, and the model boundary.
