# Air Quality Dashboard (CCS3133 project)

Interactive Streamlit dashboard for the UCI Air Quality dataset (Vito, 2008, DOI 10.24432/C59K5F),
using the cleaned file `air_quality_clean.csv` from the data preparation notebook.

## Run it on your computer
1. Install Python 3.10 or newer.
2. Open a terminal in this folder and run: `pip install -r requirements.txt`
3. Start it: `streamlit run app.py` (it opens in your browser at http://localhost:8501)

## What is on the dashboard
- Filters (sidebar, 6): pollutant, date range, day type, hour of day, season, high-level threshold.
- KPI cards (4): average level, highest hourly reading, % of hours above threshold, hours shown.
- Charts: V1 daily line chart (compare pollutants), V2 hourly bar chart (weekday vs weekend),
  bar chart by day of week, V3 histogram, V7 donut of low/moderate/high hours, V4 monthly box plot,
  V5 scatter plot (vs sensor, weather or another pollutant, coloured by temperature), V6 correlation heatmap.
- Data tab: filtered table, CSV download, and notes on how to read the charts.
