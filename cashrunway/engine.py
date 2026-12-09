"""Seeded cash-flow paths in integer paise."""
from dataclasses import dataclass
from datetime import date, timedelta
from random import Random

START = date(2027, 1, 4)
DAYS = 56
DELAY_RULE = ((50, 0), (77, 3), (93, 7), (100, 14))


@dataclass(frozen=True)
class Event:
    label: str
    day: int
    amount_minor: int


def fixture():
    """A fictional print studio with lumpy receivables and fixed outflows."""
    invoices = (
        (3, 40000), (8, 78000), (15, 62000), (20, 110000),
        (24, 53000), (31, 86000), (37, 70000), (45, 96000), (51, 42000),
    )
    expenses = (
        ("Rent & utilities", 0, 42000), ("Paper supplier", 4, 62000),
        ("Payroll", 11, 108000), ("Equipment lease", 16, 44000),
        ("Paper supplier", 19, 75000), ("Payroll", 25, 108000),
        ("Rent & utilities", 28, 42000), ("Equipment lease", 33, 44000),
        ("Paper supplier", 36, 67000), ("Payroll", 39, 108000),
        ("Paper supplier", 47, 59000), ("Payroll", 53, 108000),
    )
    events = [Event(f"Client invoice {i:02}", day, value * 100)
              for i, (day, value) in enumerate(invoices, 1)]
    events.extend(Event(label, day, -value * 100) for label, day, value in expenses)
    return tuple(sorted(events, key=lambda event: event.day))


def cash_path(events, opening_minor, delays, days=DAYS):
    """Net events at day close, in the half-open interval [0, days)."""
    flows = [0] * days
    invoice_delays = iter(delays)
    for event in events:
        due = event.day
        if event.amount_minor > 0:
            due += next(invoice_delays)
        if 0 <= due < days:
            flows[due] += event.amount_minor
    balance = opening_minor
    path = []
    for flow in flows:
        balance += flow
        path.append(balance)
    return path


def percentile(values, pct):
    """Nearest rank on a non-empty sample, retaining integer paise."""
    ordered = sorted(values)
    return ordered[(pct * len(ordered) + 99) // 100 - 1]


def first_negative(path):
    return next((day for day, balance in enumerate(path) if balance < 0), None)


def stamp(day):
    return (START + timedelta(days=day)).isoformat()


def summarize(paths, opening_minor):
    week_ends = range(6, DAYS, 7)
    first_counts = [0] * len(week_ends)
    minima = []
    endings = []
    for path in paths:
        minima.append(min(opening_minor, min(path)))
        endings.append(path[-1])
        first = first_negative(path)
        if first is not None:
            first_counts[first // 7] += 1
    return {
        "shortfall_trials": sum(first_counts),
        "median_min_minor": percentile(minima, 50),
        "median_end_minor": percentile(endings, 50),
        "weeks": [
            {"date": stamp(end), "low": percentile([row[end] for row in paths], 10),
             "mid": percentile([row[end] for row in paths], 50),
             "high": percentile([row[end] for row in paths], 90),
             "first_shortfalls": first_counts[index]}
            for index, end in enumerate(week_ends)
        ],
    }


def validate(opening_minor, extra_delay, trials, seed):
    specs = (
        (opening_minor, 0, 1_000_000_000, "Opening cash", "paise"),
        (extra_delay, 0, 30, "Extra delay", "days"),
        (trials, 50, 2000, "Trial count", "runs"),
        (seed, 0, 999_999_999, "Seed", ""),
    )
    for value, lower, upper, label, unit in specs:
        if type(value) is not int or not lower <= value <= upper:
            raise ValueError(f"{label} must be a whole number from {lower:,} to {upper:,} {unit}.".replace(" .", "."))


def simulate(opening_minor=28_000_000, extra_delay=7, trials=500, seed=42):
    validate(opening_minor, extra_delay, trials, seed)
    events = fixture()
    invoice_count = sum(row.amount_minor > 0 for row in events)
    rng = Random(seed)
    on_time = cash_path(events, opening_minor, [0] * invoice_count)
    first = first_negative(on_time)
    typical, stress = [], []
    paired = {"both": 0, "stress_only": 0, "typical_only": 0, "neither": 0}
    for _ in range(trials):
        rolls = (rng.randrange(100) for _ in range(invoice_count))
        delays = [next(days for ceiling, days in DELAY_RULE if roll < ceiling) for roll in rolls]
        usual_path = cash_path(events, opening_minor, delays)
        typical.append(usual_path)
        late_path = cash_path(events, opening_minor, [delay + extra_delay for delay in delays])
        stress.append(late_path)
        normal_shortfall = first_negative(usual_path) is not None
        stress_shortfall = first_negative(late_path) is not None
        if normal_shortfall:
            paired["both" if stress_shortfall else "typical_only"] += 1
        else:
            paired["stress_only" if stress_shortfall else "neither"] += 1
    return {
        "settings": {"opening_minor": opening_minor, "extra_delay": extra_delay, "trials": trials, "seed": seed},
        "start": START.isoformat(),
        "on_time": {
            "min_minor": min(opening_minor, min(on_time)),
            "end_minor": on_time[-1],
            "first_negative_date": stamp(first) if first is not None else None,
            "weeks": [on_time[end] for end in range(6, DAYS, 7)],
        },
        "typical": summarize(typical, opening_minor),
        "stress": summarize(stress, opening_minor),
        "paired_shortfalls": paired,
        "events": [{"label": event.label, "date": stamp(event.day), "amount_minor": event.amount_minor}
                   for event in events],
    }
