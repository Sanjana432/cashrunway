# Engineering walkthrough

## Reproduce the comparison

Use the [README setup](README.md) to start the bundled demo and run the checks.

Keep invoices fixed and delay collections over the same forecast weeks. Compare the opening balance, weekly flows, and minimum projected balance.

## Verify the result

Read the paired shortfall table. The default run shows 112 shortfalls in both cases, 367 under stress only, and 21 in neither case. Zero added delay should move every trial into the both or neither category.

## Explain the tradeoff

Cash timing and accrued revenue are separate. A reliable operating forecast would also account for partial payments, taxes, recurring obligations, and uncertain collection dates.
