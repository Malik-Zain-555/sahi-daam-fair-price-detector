# About the model

**Data.** 7,635 distinct Islamabad houses for sale, from public zameen.com listings collected in
autumn 2026. Only the trained model and per-area summary figures are included here, not the listings.

**Method.** Gradient-boosted trees that predict log price from area, bedrooms, bathrooms, location and
location type (sector, society or other). Locations with fewer than 30 listings share one "Others" group.

**Accuracy.** Tested with 5-fold cross-validation, where each house is priced by a model that never saw it:

- average error 17.3%
- median error 11.7%, so half of the estimates are closer than that

These compare against asking prices. Accuracy against final sale prices is unknown.

**Typical range.** The middle 80% of asking-to-estimate ratios in those tests. Locations with
100 or more listings use their own ratios, and smaller ones use those of their location type.

**Units.** 1 kanal = 20 marla. 1 marla = 225 sq ft = 25 sq yd. Some areas use a marla of 250 or
272 sq ft, so when a listing gives square feet or yards, confirm its size in marla if you can.

**Not covered.** Rent, plots, flats, commercial property and other cities.
