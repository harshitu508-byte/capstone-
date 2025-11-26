# main.py
import pandas as pd
from pathlib import Path

def load_all_data(data_dir="data"):
    data_path = Path(data_dir)
    all_rows = []
    log = []

    for csv_file in data_path.glob("*.csv"):
        try:
            # building name from file name (e.g., hostel_a.csv → hostel_a)
            building_name = csv_file.stem

            df = pd.read_csv(csv_file, on_bad_lines="skip")
            # ensure required columns
            if "timestamp" not in df.columns or "kwh" not in df.columns:
                log.append(f"Missing required columns in {csv_file.name}")
                continue

            # add building column if not present
            if "building" not in df.columns:
                df["building"] = building_name

            all_rows.append(df)

        except FileNotFoundError:
            log.append(f"File not found: {csv_file}")
        except Exception as e:
            log.append(f"Error reading {csv_file.name}: {e}")

    if not all_rows:
        raise ValueError("No valid CSV files found in /data/ directory")

    df_combined = pd.concat(all_rows, ignore_index=True)

    # convert timestamp to datetime
    df_combined["timestamp"] = pd.to_datetime(df_combined["timestamp"], errors="coerce")
    df_combined = df_combined.dropna(subset=["timestamp", "kwh"])

    return df_combined, log
# analysis.py
import pandas as pd

def calculate_daily_totals(df):
    df = df.set_index("timestamp").sort_index()
    daily = df.resample("D")["kwh"].sum().reset_index()
    daily.rename(columns={"kwh": "daily_kwh"}, inplace=True)
    return daily

def calculate_weekly_aggregates(df):
    df = df.set_index("timestamp").sort_index()
    weekly = df.resample("W")["kwh"].sum().reset_index()
    weekly.rename(columns={"kwh": "weekly_kwh"}, inplace=True)
    return weekly

def building_wise_summary(df):
    # one row per building with mean, min, max, total
    summary = df.groupby("building")["kwh"].agg(
        mean_kwh="mean",
        min_kwh="min",
        max_kwh="max",
        total_kwh="sum"
    ).reset_index()
    return summary
from analysis import calculate_daily_totals, calculate_weekly_aggregates, building_wise_summary

df, log = load_all_data()

daily_totals = calculate_daily_totals(df)
weekly_totals = calculate_weekly_aggregates(df)
building_summary = building_wise_summary(df)
# models.py
class MeterReading:
    def _init_(self, timestamp, kwh):
        self.timestamp = timestamp
        self.kwh = kwh

class Building:
    def _init_(self, name):
        self.name = name
        self.meter_readings = []

    def add_reading(self, reading: MeterReading):
        self.meter_readings.append(reading)

    def calculate_total_consumption(self):
        return sum(r.kwh for r in self.meter_readings)

    def generate_report(self):
        total = self.calculate_total_consumption()
        count = len(self.meter_readings)
        avg = total / count if count > 0 else 0
        return {
            "building": self.name,
            "total_kwh": total,
            "num_readings": count,
            "avg_kwh_per_reading": avg
        }

class BuildingManager:
    def _init_(self):
        self.buildings = {}

    def get_or_create_building(self, name):
        if name not in self.buildings:
            self.buildings[name] = Building(name)
        return self.buildings[name]

    def load_from_dataframe(self, df):
        # df must have columns: building, timestamp, kwh
        for _, row in df.iterrows():
            b = self.get_or_create_building(row["building"])
            reading = MeterReading(row["timestamp"], row["kwh"])
            b.add_reading(reading)

    def generate_all_reports(self):
        return [b.generate_report() for b in self.buildings.values()]
    from models import BuildingManager

manager = BuildingManager()
manager.load_from_dataframe(df)
building_reports = manager.generate_all_reports()
# visualize.py
import matplotlib.pyplot as plt
import pandas as pd

def create_dashboard(df, daily_totals, weekly_totals, output_path="output/dashboard.png"):
    # ensure timestamp is datetime
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    # --------- trend line: daily consumption for all buildings combined ----------
    fig, axes = plt.subplots(3, 1, figsize=(10, 12))
    ax1, ax2, ax3 = axes

    ax1.plot(daily_totals["timestamp"], daily_totals["daily_kwh"], marker="o")
    ax1.set_title("Daily Total Energy Consumption")
    ax1.set_xlabel("Date")
    ax1.set_ylabel("kWh")

    # --------- bar chart: average weekly usage per building ----------
    weekly_by_building = (df
                          .set_index("timestamp")
                          .groupby("building")["kwh"]
                          .resample("W")
                          .sum()
                          .groupby("building")
                          .mean()
                          .reset_index(name="avg_weekly_kwh"))

    ax2.bar(weekly_by_building["building"], weekly_by_building["avg_weekly_kwh"])
    ax2.set_title("Average Weekly Usage by Building")
    ax2.set_xlabel("Building")
    ax2.set_ylabel("Average weekly kWh")
    ax2.tick_params(axis="x", rotation=45)

    # --------- scatter plot: peak-hour consumption vs time/building ----------
    df["hour"] = df["timestamp"].dt.hour
    # approximate “peak hour” as rows where kwh is above 90th percentile
    threshold = df["kwh"].quantile(0.9)
    peak = df[df["kwh"] >= threshold]

    scatter = ax3.scatter(peak["hour"], peak["kwh"], c=peak["kwh"], cmap="viridis")
    ax3.set_title("Peak-Hour Consumption")
    ax3.set_xlabel("Hour of day")
    ax3.set_ylabel("kWh")
    fig.colorbar(scatter, ax=ax3, label="kWh")

    fig.tight_layout()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path)
    plt.close(fig)
    # visualize.py
import matplotlib.pyplot as plt
import pandas as pd

def create_dashboard(df, daily_totals, weekly_totals, output_path="output/dashboard.png"):
    # ensure timestamp is datetime
    df = df.copy()
    df["timestamp"] = pd.to_datetime(df["timestamp"])

    # --------- trend line: daily consumption for all buildings combined ----------
    fig, axes = plt.subplots(3, 1, figsize=(10, 12))
    ax1, ax2, ax3 = axes

    ax1.plot(daily_totals["timestamp"], daily_totals["daily_kwh"], marker="o")
    ax1.set_title("Daily Total Energy Consumption")
    ax1.set_xlabel("Date")
    ax1.set_ylabel("kWh")

    # --------- bar chart: average weekly usage per building ----------
    weekly_by_building = (df
                          .set_index("timestamp")
                          .groupby("building")["kwh"]
                          .resample("W")
                          .sum()
                          .groupby("building")
                          .mean()
                          .reset_index(name="avg_weekly_kwh"))

    ax2.bar(weekly_by_building["building"], weekly_by_building["avg_weekly_kwh"])
    ax2.set_title("Average Weekly Usage by Building")
    ax2.set_xlabel("Building")
    ax2.set_ylabel("Average weekly kWh")
    ax2.tick_params(axis="x", rotation=45)

    # --------- scatter plot: peak-hour consumption vs time/building ----------
    df["hour"] = df["timestamp"].dt.hour
    # approximate “peak hour” as rows where kwh is above 90th percentile
    threshold = df["kwh"].quantile(0.9)
    peak = df[df["kwh"] >= threshold]

    scatter = ax3.scatter(peak["hour"], peak["kwh"], c=peak["kwh"], cmap="viridis")
    ax3.set_title("Peak-Hour Consumption")
    ax3.set_xlabel("Hour of day")
    ax3.set_ylabel("kWh")
    fig.colorbar(scatter, ax=ax3, label="kWh")

    fig.tight_layout()
    Path(output_path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output_path)
    plt.close(fig)
    from visualize import create_dashboard

create_dashboard(df, daily_totals, weekly_totals)
from pathlib import Path

def save_outputs(df, building_summary, daily_totals, weekly_totals, output_dir="output"):
    out_path = Path(output_dir)
    out_path.mkdir(exist_ok=True, parents=True)

    # cleaned data
    df.to_csv(out_path / "cleaned_energy_data.csv", index=False)

    # building summary
    building_summary.to_csv(out_path / "building_summary.csv", index=False)

    # optional: daily, weekly
    daily_totals.to_csv(out_path / "daily_totals.csv", index=False)
    weekly_totals.to_csv(out_path / "weekly_totals.csv", index=False)

def generate_summary_text(df, building_summary, daily_totals, weekly_totals, output_dir="output"):
    out_path = Path(output_dir)
    total_campus_consumption = df["kwh"].sum()

    # highest consuming building
    top_row = building_summary.sort_values("total_kwh", ascending=False).iloc[0]
    top_building = top_row["building"]
    top_building_kwh = top_row["total_kwh"]

    # peak load time (timestamp with max kwh)
    peak_row = df.loc[df["kwh"].idxmax()]
    peak_time = peak_row["timestamp"]
    peak_value = peak_row["kwh"]

    # simple trend descriptions
    first_day = daily_totals.iloc[0]
    last_day = daily_totals.iloc[-1]

    summary_lines = [
        f"Total campus consumption: {total_campus_consumption:.2f} kWh",
        f"Highest-consuming building: {top_building} ({top_building_kwh:.2f} kWh)",
        f"Peak load time: {peak_time} with {peak_value:.2f} kWh",
        f"Daily trend: {first_day['timestamp'].date()} = {first_day['daily_kwh']:.2f} kWh, "
        f"{last_day['timestamp'].date()} = {last_day['daily_kwh']:.2f} kWh",
    ]

    with open(out_path / "summary.txt", "w", encoding="utf-8") as f:
        for line in summary_lines:
            f.write(line + "")

    # optionally print
    for line in summary_lines:
        print(line)
        save_outputs(df, building_summary, daily_totals, weekly_totals)
generate_summary_text(df, building_summary, daily_totals, weekly_totals)
        
                
