#!/usr/bin/env python3
"""Check whether an Islamabad house asking price looks fair.

Standard library only. No network access. Reads model.json next to this file.

  check_price.py --location "F-7/2" --area "1 kanal" --beds 5 --baths 6 --price "12 crore"
  check_price.py --csv listings.csv      (columns: location, area, beds, baths, price)
  check_price.py --list-locations
"""
import argparse
import csv
import difflib
import json
import math
import re
import struct
import sys
from pathlib import Path

THRESHOLD = 15  # % away from the estimate before a price is called over/under
SUSPICIOUS = -50  # % below the estimate where a data problem is likelier than a bargain

AREA_UNITS = [  # unit pattern, marlas per unit (1 marla = 225 sq ft = 25 sq yd)
    (r"kanals?", 20), (r"marlas?", 1),
    (r"sq\.?\s*(?:yards?|yds?)|square\s*yards?|gaz", 1 / 25),
    (r"sq\.?\s*(?:feet|foot|ft)|square\s*(?:feet|foot)|sqft", 1 / 225),
]
# These share area names with Islamabad (Gulberg, DHA, Bahria Town), so check for them first
OTHER_CITIES = ("lahore", "karachi", "rawalpindi", "pindi", "peshawar", "multan", "faisalabad",
                "gujranwala", "sialkot", "quetta", "hyderabad", "abbottabad")
PRICE_UNITS = [(r"arabs?", 10000), (r"crores?|cr", 100), (r"lakhs?|lacs?", 1)]


class InputError(ValueError):
    pass


def load_model():
    return json.loads((Path(__file__).parent / "model.json").read_text(encoding="utf-8"))


def parse_quantity(text, units, what):
    """Turn '1 kanal 5 marla' or '1.5 crore' into one number; units are required."""
    rest, total, found = str(text).lower().replace(",", ""), 0.0, False
    for pattern, factor in units:
        regex = rf"(\d+(?:\.\d+)?)\s*(?:{pattern})(?![a-z])"
        for number in re.findall(regex, rest):
            total, found = total + float(number) * factor, True
        rest = re.sub(regex, " ", rest)
    if not found or re.search(r"[\d-]", rest):
        raise InputError(f"Cannot read {what} '{text}'")
    if total <= 0:
        raise InputError(f"{what} must be above zero")
    return total


def parse_area(text):
    try:
        return parse_quantity(text, AREA_UNITS, "area")
    except InputError as e:
        raise InputError(f"{e}. Give a unit, e.g. '10 marla', '1 kanal', '500 sq yd'.") from None


def parse_price(text):
    plain = re.sub(r"\b(?:pkr|rs)\b\.?|,|\s", "", str(text).lower())
    if re.fullmatch(r"\d+(\.\d+)?", plain):
        rupees = float(plain)
        if rupees >= 1_000_000:  # a bare number this large can only be rupees
            return rupees / 100_000
        raise InputError(f"Price '{text}' has no unit. Use e.g. '550 lakh' or '5.5 crore'.")
    try:
        return parse_quantity(re.sub(r"\b(?:pkr|rs)\b\.?", "", str(text).lower()), PRICE_UNITS, "price")
    except InputError as e:
        raise InputError(f"{e}. Use e.g. '550 lakh' or '5.5 crore'.") from None


def parse_rooms(value, what, top):
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise InputError(f"{what} is missing or not a number") from None
    if not number.is_integer() or not 1 <= number <= top:
        raise InputError(f"{what} must be a whole number from 1 to {top}")
    return int(number)


def match_location(model, text):
    """Return the model's location group, or raise with suggestions."""
    known = {name.lower(): name for name in model["locations"]}
    known.update(model["aliases"])
    whole = re.sub(r"\s+", " ", str(text).lower()).strip()
    pieces = [p.strip() for p in whole.split(",") if p.strip() not in ("", "islamabad", "pakistan")]
    unknown = " ".join(p for p in pieces if p not in known)
    city = next((c for c in OTHER_CITIES if re.search(rf"\b{c}\b", unknown)), None)
    if city:
        raise InputError(f"'{text}' is in {city.title()}. Only Islamabad is covered.")
    for piece in pieces:
        for name in (piece, re.sub(r"^sector ", "", piece)):
            name = re.sub(r"^([a-z])[ -]?(\d+)(?=$|/|\s)", r"\1-\2", name)  # f7, F 7 -> f-7
            name = re.sub(r"^dha (?=phase)", "dha defence ", name)
            for candidate in (name, re.sub(r"/\d+$", "", name)):
                if candidate in known:
                    return known[candidate]
    close = difflib.get_close_matches(pieces[0] if pieces else whole, known, n=4, cutoff=0.6)
    hint = f" Close names: {', '.join(close)}." if close else ""
    raise InputError(f"Location '{text}' is not in the data.{hint} See --list-locations.")


def predict(model, area, beds, baths, location):
    """Estimated asking price in lakh."""
    kind = model["locations"][location]["type"]
    values = {"area": area, "beds": beds, "baths": baths, f"loc:{location}": 1, f"type:{kind}": 1}
    x = [values.get(name, 0) for name in model["features"]]
    # Trees were trained on 32-bit floats, so round the inputs the same way
    x = struct.unpack(f"{len(x)}f", struct.pack(f"{len(x)}f", *x))
    total = model["base"]
    for tree in model["trees"]:
        node = tree[0]
        while isinstance(node, list):
            feature, threshold, left, right = node
            node = tree[left if x[feature] <= threshold else right]
        total += model["learning_rate"] * node
    return math.expm1(total)


def check(model, location, area, beds, baths, price=None):
    loc = match_location(model, location)
    info = model["locations"][loc]
    marla = parse_area(area)
    if not 1 <= marla <= 400:
        raise InputError("Area is outside the model's data (1 to 400 marla)")
    beds, baths = parse_rooms(beds, "beds", 11), parse_rooms(baths, "baths", 10)
    estimate = predict(model, marla, beds, baths, loc)
    low, high = (estimate * b for b in info["band"])
    warnings = []
    if loc == "Others":
        warnings.append("Few listings for this area, so it is priced with a mix of small areas. Low confidence.")
    elif info["listings"] < 50:
        warnings.append(f"Only {info['listings']} listings for this location. Lower confidence.")
    if not info["area"][0] <= marla <= info["area"][1]:
        warnings.append("Unusual size for this location. The estimate is less reliable.")
    if beds == 1 or beds >= 8:
        warnings.append("Few houses in the data have this many bedrooms.")
    result = {
        "location_input": location, "location_used": loc, "area_marla": round(marla, 2),
        "beds": beds, "baths": baths, "estimate_lakh": round(estimate),
        "typical_range_lakh": [round(low), round(high)],
        "area_median_lakh_per_marla": info["median_lakh_per_marla"],
    }
    if price not in (None, ""):
        asking = parse_price(price)
        diff = (asking - estimate) / estimate * 100
        if diff < SUSPICIOUS:
            verdict = "Suspicious"
            warnings.append("Far below the estimate. Check for a typo, a token/instalment amount, "
                            "a file or plot, or a scam before treating it as a bargain.")
        elif diff > THRESHOLD:
            verdict = "Overpriced"
        elif diff < -THRESHOLD:
            verdict = "Underpriced"
        else:
            verdict = "Fair"
        result.update(asking_lakh=round(asking, 1), difference_pct=round(diff, 1), verdict=verdict,
                      outside_typical_range=not low <= asking <= high)
    result["warnings"] = warnings
    return result


def check_csv(model, path):
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        reader.fieldnames = [(n or "").strip().lower() for n in reader.fieldnames or []]
        missing = {"location", "area", "beds", "baths", "price"} - set(reader.fieldnames)
        if missing:
            raise InputError(f"CSV is missing columns: {', '.join(sorted(missing))}")
        results = []
        for row in reader:
            try:
                item = check(model, *(row[k] for k in ("location", "area", "beds", "baths", "price")))
            except InputError as e:
                item = {"location_input": row["location"], "error": str(e)}
            results.append({"line": reader.line_num, **item})
    return results


def main():
    ap = argparse.ArgumentParser(description="Check an Islamabad house asking price.")
    for name in ("location", "area", "beds", "baths", "price", "csv"):
        ap.add_argument(f"--{name}")
    ap.add_argument("--list-locations", action="store_true")
    args = ap.parse_args()
    model = load_model()
    try:
        if args.list_locations:
            out = {n: {k: i[k] for k in ("type", "listings", "median_lakh_per_marla")}
                   for n, i in model["locations"].items()}
        elif args.csv:
            out = check_csv(model, args.csv)
        else:
            missing = [n for n in ("location", "area", "beds", "baths") if not getattr(args, n)]
            if missing:
                raise InputError(f"Missing: {', '.join(missing)}")
            out = check(model, args.location, args.area, args.beds, args.baths, args.price)
    except (InputError, OSError) as e:
        print(json.dumps({"error": str(e)}, ensure_ascii=False))
        return 1
    print(json.dumps(out, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
