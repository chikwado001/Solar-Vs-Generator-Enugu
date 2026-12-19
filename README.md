# Solar vs Generator: Cost Simulation for a Small Shop in Enugu

A Python cost model comparing solar + battery with a petrol generator for one real small shop in Enugu, Nigeria.
**Simulation only. No hardware was built and nothing was tested in the field.**

## The problem
Grid supply in Nigeria is unreliable, so shops run petrol generators. A Genesis Analytics study (released 1 Dec 2026)
estimates about 41 million small businesses and 17 million households rely on petrol and diesel generators, spending
around USD 8 billion a year on fuel, and that petrol rose from NGN 173 to NGN 1,596 per litre between May 2022 and May 2026.
Reported grid supply fell from an average of 4,600 MW in 2025 to below 3,500 MW in early 2026.
The question: which costs less for this shop, and how many months until solar pays for itself?

Sources
- Sun King press release, 1 Dec 2026: https://ng.sunking.com/news/solar-slashes-energy-costs-and-lights-up-nigerias-small-business-economy-study-finds/
- Genesis Analytics project page: https://www.genesis-analytics.com/projects/lighting-the-way-the-socioeconomic-impact-of-standalone-solar-in-nigeria
- Financial Vanguard via allAfrica, 23 Mar 2026: https://allafrica.com/stories/202603240403.html

## What the model does
- Adds up the shop's appliance load (labels for watts, owner for hours).
- Sizes solar for the load during the 7 hours a day the shop runs its generator. Grid cost is the same with or without solar, so it is left out.
- Sizes panels on the weakest-sun month (August) using NASA POWER data, 2016-2025, averaged by month.
- Takes three complete packages from Enugu listings (Low, Mid, High) and checks that each is big enough (panels, battery, inverter including freezer start-up).
- Compares each package against the generator's monthly cost and reports payback, 5-year cost and battery reserve.

## How to run
```
pip install matplotlib
python solar_vs_generator.py
```
To test a different system, edit the `SCENARIOS` block at the top of the script.

## Results (listing prices of 19 Dec 2026)
Generator: 5 litres/day = N211,500/month including oil and repairs, N12,690,000 over 5 years.

| Scenario | Package | Upfront incl. install (N) | Payback | 5-year solar cost (N) | Battery reserve (days) |
|---|---|---|---|---|---|
| Low | 1.5 kVA inverter, 1 x 220 Ah lead-acid battery, 2 x 450 W panels | 1,210,000 | 5.8 months | 1,561,000 | 0.6 |
| Mid | 2.5 kVA inverter, 3 kWh lithium battery, 3 x 620 W panels | 2,035,000 | 9.8 months | 2,238,500 | 1.3 |
| High | 3 kVA inverter, 5 kWh lithium battery, 4 x 600 W panels | 2,563,000 | 12.4 months | 2,819,300 | 2.1 |

The script also prints payback at different petrol prices and fuel-use levels.

## Data and inputs
- Generator: Tiger TG2700, 2.0 kW continuous. Fuel use 5 L/day over 7 h/day = 0.71 L/h, from the owner's written record (1 week). The manual gives 0.8 L/h at 75% load (cross-check). Oil and repairs N9,000/month. Petrol N1,350/litre (MRS price board, 18 Dec 2026).
- Appliances: LED lights x6 (30 W), freezer 115 W (24 h, duty 0.5 assumed), ceiling fan 70 W, TV/POS/phone charging 88 W.
- Solar packages (Jiji.ng, Enugu; screenshots in `screenshots/`):
  - Low, N1,100,000: https://jiji.ng/enugu-north/power-equipments/1-5kva-solar-inverter-package-with-battery-solar-panel-yCUmoIr32kCeo74XMSaMDtx9.html
  - Mid, N1,850,000 ("2.5kva Inverter, 3kwh Lithium Battery, 3 Unit 620w Solar Panel") and High, N2,330,000 ("3kva Inverter, 5kwh Lithium Battery, 4 Unit 600w Solar Panel"): https://jiji.ng/enugu/297-lithium-ion-battery/solar
  - Replacement lead-acid battery price (Glow Energy 220Ah, N230,000) and 3-year warranty example (Luminous 220Ah): https://jiji.ng/enugu-north/297-tubular-battery
- Assumed (not from sellers): battery usable share and efficiency (lead-acid 50% / 80%, lithium 80% / 90%), lead-acid life 36 months, installation allowance 10% of package price, upkeep 2% of system cost a year, performance ratio 0.75, night share 0.40, inverter margin 1.25, freezer start-up 4x running watts.

## Limits
- One shop, simulation only.
- The generator burns more than the listed appliances explain (0.34 kWh per litre of fuel). It may power unlisted items, so savings may be overstated.
- Fuel record is handwritten, one week, fuel bought rather than burned.
- Hardware comes from marketplace listings; packages are sold as complete sets, but listings do not state inverter voltage or charge-controller details.
- Grid supply is not modelled; the 7 generator hours are assumed to fall inside opening hours.
- Panels sized on monthly average sun; supply is not guaranteed on cloudy days.
- No price changes over time, no panel tilt; NASA data is a regional estimate (about 0.5 x 0.625 degree grid cell).

## Files
- `solar_vs_generator.py`: the model
- `Solar vs Generator Report.pdf`: the 2-page report
- `cost_chart.png`: cumulative cost chart
- `data/`: NASA POWER CSV and monthly averages (Excel), owner's fuel record
- `screenshots/`: Excel work, package listings, appliance labels, petrol price board
