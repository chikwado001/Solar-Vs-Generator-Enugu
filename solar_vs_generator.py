"""
Solar + battery vs petrol generator: cost model for a small shop in Enugu, Nigeria.

This is a simulation. It was not built or tested in the field.

The shop also receives grid power. Grid spending is the same whether or not solar
is installed, so it is left out of the comparison. The solar system is sized to
carry the shop's load only during the hours the petrol generator currently runs.

Inputs
    - Appliance ratings read from labels at the shop; usage hours from the owner.
    - Monthly peak sun hours from NASA POWER (ALLSKY_SFC_SW_DWN, 2016-2025,
      6.46 N, 7.55 E), averaged per calendar month.
    - Three complete solar packages (Low, Mid, High) from Enugu online listings
      observed on 19 Dec 2026, each checked against the size this shop needs.
    - Generator: Tiger TG2700 (2.0 kW continuous). Fuel use comes from the owner's
      one-week record (5 litres bought per day, 7 hours run per day).

Run:  python solar_vs_generator.py
Output: results printed to the console; cost_chart.png saved next to the script.
"""

import matplotlib.pyplot as plt

# ---------------------------------------------------------------------------
# Load: (name, watts, hours on per day, duty cycle)
# Duty is the share of "on" time the appliance actually draws power.
# ---------------------------------------------------------------------------
APPLIANCES = [
    ("LED lights x6", 30, 12, 1.0),            # 6 x 5 W
    ("Freezer", 115, 24, 0.5),
    ("Ceiling fan", 70, 12, 1.0),
    ("TV / POS / phone charging", 88, 12, 1.0),  # 58 W + 10 W + 20 W
]
FREEZER_START_FACTOR = 4   # start-up draw as a multiple of running watts (assumed)

# Mean daily irradiance (kWh/m2/day) by month, January to December.
PEAK_SUN_HOURS = [5.33, 5.18, 4.97, 5.09, 4.93, 4.47,
                  4.03, 3.98, 4.25, 4.63, 5.18, 5.21]

# ---------------------------------------------------------------------------
# System assumptions
# ---------------------------------------------------------------------------
PERFORMANCE_RATIO = 0.75   # losses from heat, wiring and dust
NIGHT_FRACTION = 0.40      # share of the covered energy used when there is no sun
INVERTER_MARGIN = 1.25     # headroom over the combined appliance load

# ---------------------------------------------------------------------------
# Solar systems (Naira). Each is a complete package sold as one listing.
#   price         : package price
#   panel_kwp     : installed panel size
#   battery_kwh   : nominal battery capacity
#   battery_cost  : price of one replacement battery (lead-acid only)
#   dod, eff      : usable share and round-trip efficiency of the battery (assumed)
#   life_months   : battery replacement age within the 5-year cost (assumed)
#   inverter_kw   : continuous inverter output (kVA x 0.8)
#   install       : installation allowance as a share of package price (assumed)
#   upkeep        : yearly maintenance as a share of total system cost (assumed)
# ---------------------------------------------------------------------------
SCENARIOS = {
    "Low": dict(      # 1.5 kVA inverter, 1 x 12 V 220 Ah tubular battery, 2 x 450 W panels
        parts="1.5 kVA inverter, 1 x 220 Ah lead-acid battery, 2 x 450 W panels",
        price=1_100_000,
        panel_kwp=2 * 0.45, battery_kwh=12 * 220 / 1000, battery_cost=230_000,
        dod=0.50, eff=0.80, life_months=36, inverter_kw=1.5 * 0.8,
        install=0.10, upkeep=0.02),
    "Mid": dict(      # 2.5 kVA inverter, 3 kWh lithium battery, 3 x 620 W panels
        parts="2.5 kVA inverter, 3 kWh lithium battery, 3 x 620 W panels",
        price=1_850_000,
        panel_kwp=3 * 0.62, battery_kwh=3.0, battery_cost=0,
        dod=0.80, eff=0.90, life_months=None, inverter_kw=2.5 * 0.8,
        install=0.10, upkeep=0.02),
    "High": dict(     # 3 kVA inverter, 5 kWh lithium battery, 4 x 600 W panels
        parts="3 kVA inverter, 5 kWh lithium battery, 4 x 600 W panels",
        price=2_330_000,
        panel_kwp=4 * 0.60, battery_kwh=5.0, battery_cost=0,
        dod=0.80, eff=0.90, life_months=None, inverter_kw=3.0 * 0.8,
        install=0.10, upkeep=0.02),
}

# ---------------------------------------------------------------------------
# Generator
# ---------------------------------------------------------------------------
GENERATOR_HOURS_PER_DAY = 7
FUEL_LITRES_PER_DAY = 5                      # owner's one-week record
FUEL_LITRES_PER_HOUR = FUEL_LITRES_PER_DAY / GENERATOR_HOURS_PER_DAY
PETROL_PRICE_PER_LITRE = 1_350
GENERATOR_UPKEEP_PER_MONTH = 9_000
DAYS_PER_MONTH = 30

PETROL_FACTORS = [0.5, 0.75, 1.0, 1.25, 1.5]
FUEL_SENSITIVITY = [0.3, 0.4, 0.5, 0.6, FUEL_LITRES_PER_HOUR, 0.8]  # 0.8 = manual, 75% load
HORIZON_MONTHS = 60


def total_daily_energy_kwh():
    """Energy the shop uses over a full day, from any supply."""
    return sum(w * h * duty for _, w, h, duty in APPLIANCES) / 1000


def covered_energy_kwh():
    """Energy used while the generator runs: the part solar has to replace."""
    return sum(w * min(h, GENERATOR_HOURS_PER_DAY) * duty
               for _, w, h, duty in APPLIANCES) / 1000


def requirements(s):
    """Panel kWp, nominal battery kWh and inverter kW this shop needs."""
    energy = covered_energy_kwh()
    total_watts = sum(w for _, w, _, _ in APPLIANCES)  # everything on together
    freezer_watts = next(w for n, w, _, _ in APPLIANCES if n == "Freezer")
    start_watts = total_watts + freezer_watts * (FREEZER_START_FACTOR - 1)
    pv_kwp = energy / (min(PEAK_SUN_HOURS) * PERFORMANCE_RATIO)
    battery_kwh = energy * NIGHT_FRACTION / (s["dod"] * s["eff"])
    inverter_kw = max(total_watts * INVERTER_MARGIN, start_watts) / 1000
    return pv_kwp, battery_kwh, inverter_kw


def solar_costs(s):
    upfront = s["price"] * (1 + s["install"])
    return dict(upfront=upfront, upkeep_month=upfront * s["upkeep"] / 12)


def generator_cost_per_month(price_factor=1.0, fuel=None):
    fuel = FUEL_LITRES_PER_HOUR if fuel is None else fuel
    return (fuel * GENERATOR_HOURS_PER_DAY * PETROL_PRICE_PER_LITRE * price_factor
            * DAYS_PER_MONTH + GENERATOR_UPKEEP_PER_MONTH)


def payback_months(c, gen_month):
    """Months until generator savings equal the upfront solar cost."""
    saving = gen_month - c["upkeep_month"]
    return None if saving <= 0 else c["upfront"] / saving


def solar_total(c, s, month):
    """Cumulative solar spending, including battery replacements."""
    replacements = month // s["life_months"] if s["life_months"] else 0
    return c["upfront"] + c["upkeep_month"] * month + s["battery_cost"] * replacements


def fmt(value):
    return "never" if value is None else f"{value:.1f}"


def main():
    gen_month = generator_cost_per_month()
    energy = covered_energy_kwh()
    print(f"Energy used per day (all hours)  : {total_daily_energy_kwh():.2f} kWh")
    print(f"Energy used while generator runs : {energy:.2f} kWh ({GENERATOR_HOURS_PER_DAY} h/day)")
    print(f"Fuel use                         : {FUEL_LITRES_PER_HOUR:.2f} L/h "
          f"({FUEL_LITRES_PER_DAY} L/day) = {energy / FUEL_LITRES_PER_DAY:.2f} kWh per litre")
    print(f"Worst-month sun hours            : {min(PEAK_SUN_HOURS):.2f}")
    print(f"Generator cost per month         : N{gen_month:,.0f}")
    print(f"Generator cost over {HORIZON_MONTHS} months    : N{gen_month * HORIZON_MONTHS:,.0f}\n")

    print("Sizing check (needed vs bought)")
    print(f"{'Scenario':<9}{'Panels kWp':>14}{'Battery kWh':>15}{'Inverter kW':>15}{'Days of reserve':>17}")
    for name, s in SCENARIOS.items():
        need_pv, need_batt, need_inv = requirements(s)
        usable = s["battery_kwh"] * s["dod"] * s["eff"]
        ok = all([s["panel_kwp"] >= need_pv, s["battery_kwh"] >= need_batt,
                  s["inverter_kw"] >= need_inv])
        print(f"{name:<9}{s['panel_kwp']:>7.2f}/{need_pv:<6.2f}{s['battery_kwh']:>8.2f}/{need_batt:<6.2f}"
              f"{s['inverter_kw']:>8.2f}/{need_inv:<6.2f}{usable / energy:>10.1f}   "
              f"{'OK' if ok else 'TOO SMALL'}")
    print()

    results = {n: solar_costs(s) for n, s in SCENARIOS.items()}
    header = (f"{'Scenario':<9}{'Upfront (N)':>13}{'Upkeep/mo (N)':>15}"
              f"{'Payback (months)':>18}{'5-yr solar (N)':>16}")
    print(header)
    print("-" * len(header))
    for name, c in results.items():
        pb = payback_months(c, gen_month)
        five = solar_total(c, SCENARIOS[name], HORIZON_MONTHS)
        print(f"{name:<9}{c['upfront']:>13,.0f}{c['upkeep_month']:>15,.0f}{fmt(pb):>18}{five:>16,.0f}")

    print("\nPayback (months) if the petrol price changes")
    print(f"{'Petrol (N/L)':>13}{'Generator/mo (N)':>18}" + "".join(f"{n:>8}" for n in SCENARIOS))
    for factor in PETROL_FACTORS:
        g = generator_cost_per_month(factor)
        row = "".join(f"{fmt(payback_months(c, g)):>8}" for c in results.values())
        print(f"{PETROL_PRICE_PER_LITRE * factor:>13,.0f}{g:>18,.0f}{row}")

    print("\nPayback (months) if generator fuel use differs")
    print(f"{'Litres/hour':>13}{'Generator/mo (N)':>18}" + "".join(f"{n:>8}" for n in SCENARIOS))
    for lph in FUEL_SENSITIVITY:
        g = generator_cost_per_month(fuel=lph)
        row = "".join(f"{fmt(payback_months(c, g)):>8}" for c in results.values())
        print(f"{lph:>13.2f}{g:>18,.0f}{row}")

    # Chart: cumulative spending over five years
    months = list(range(HORIZON_MONTHS + 1))
    plt.figure(figsize=(8, 5))
    plt.plot(months, [gen_month * m for m in months],
             color="black", linewidth=2, label="Generator only")
    for name, s in SCENARIOS.items():
        plt.plot(months, [solar_total(results[name], s, m) for m in months],
                 label=f"Solar + battery ({name})")
    plt.xlabel("Months")
    plt.ylabel("Total money spent (Naira)")
    plt.title("Solar vs generator: cumulative cost over 5 years (model, not a field test)")
    plt.legend()
    plt.grid(alpha=0.3)
    plt.savefig("cost_chart.png", dpi=150, bbox_inches="tight")
    plt.show()


if __name__ == "__main__":
    main()
