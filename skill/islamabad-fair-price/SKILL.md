---
name: islamabad-fair-price
description: Estimates a fair asking price for a house in Islamabad, Pakistan, and labels a listing overpriced, fair, underpriced or suspicious. Use whenever someone shares or asks about an Islamabad house for sale (F-7, G-13, DHA, Bahria, B-17, Bani Gala and similar), gives a price in lakh or crore with a size in marla or kanal, asks "is this price right?" or "yeh daam sahi hai?", wants to compare or rank several listings, or needs a price to negotiate from. Houses for sale in Islamabad only, not rent, plots, flats or other cities.
---

# Islamabad Fair Price

Compares an asking price with what similar houses were listed for. A bundled model does the
estimate offline: it needs Python 3.9+ and nothing else, with no installs, API keys or network.

## Check one house

Five details are needed: location, area, beds, baths and, for a verdict, asking price. Take them
from whatever the user gave you (text, screenshot, pasted listing). Ask for anything missing
in one message. Don't guess, because each detail moves the estimate.

```bash
python3 scripts/check_price.py --location "F-7/2" --area "1 kanal" --beds 5 --baths 6 --price "36 crore"
```

Run it from this skill's folder, or use the script's full path. Always include units.
Leave out `--price` to get only an estimate.

## Check many houses

Write a CSV with the columns `location,area,beds,baths,price`, then run:

```bash
python3 scripts/check_price.py --csv listings.csv
```

Rank by `difference_pct`, lowest first. Keep "Suspicious" rows apart from the ranking, since a very
low price is more often bad data than a bargain. Report rows that have an `error` instead of dropping them.

## Read the result

| Field | Meaning |
|---|---|
| `estimate_lakh` | Estimated asking price. 100 lakh = 1 crore |
| `typical_range_lakh` | About 8 in 10 comparable listings fall in this range |
| `difference_pct` | Asking price against the estimate |
| `verdict` | Overpriced or Underpriced beyond 15%, Suspicious below -50%, otherwise Fair |
| `outside_typical_range` | `true` makes the verdict strong, `false` makes it weak |
| `location_used` | The group the location was matched to |
| `warnings` | Reasons to trust this result less. Pass them on |

If a location isn't recognised, offer the close names from the error or run `--list-locations`.
Don't swap in a different area without asking, because location changes the price several times over.

## Answer the user

Reply in the user's language, Roman Urdu included. Lead with the verdict, and show large amounts in crore:

> **Overpriced, weak signal.** Asking 36 crore, estimate 30.5 crore (+18%).
> Similar houses are usually listed between 23.5 and 42.9 crore, so this is high but not unusual.
> Worth asking the seller about: age, condition, corner or park-facing plot, basement.

(This is the result of the example command above.)

Always say these, briefly, because people may act on the answer with a lot of money:

- The estimate comes from **asking** prices, not final sale prices. Houses often sell for less.
- The data is a snapshot from autumn 2026. The older it is, the less it should be trusted.
- The model can't see age, condition, finishing, exact street or legal status.

It isn't a formal valuation. Before anyone pays, suggest they visit, check ownership documents
and compare current listings nearby.

Read `references/model.md` when the user asks how accurate this is, how it works or which units it uses.
