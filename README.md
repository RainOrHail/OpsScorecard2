# Scorecard Dashboard

A Streamlit-based dashboard for visualizing team operational metrics from Excel scorecards.

## Features

- **KPI summary cards** -- see the latest value for each metric at a glance, color-coded green/red against goal
- **Goal lines** -- dashed goal reference line on every chart
- **Conditional coloring** -- bars turn green (at/above goal) or red (below goal)
- **Smart formatting** -- auto-detects percentages, currency, and plain numbers from Goal column
- **Date range slider** -- quickly zoom in on a time window
- **Per-person sections** -- each team member gets their own KPI row and chart grid
- **Responsive 2-column chart layout**

## Excel File Format

The app expects an `.xlsx` file with the following structure (a sheet named **Scorecard** is preferred but not required):

| Who | Metric | Goal | 2024-01-01 | 2024-02-01 | ... |
|------|-----------------|------|------------|------------|-----|
| Jane | Revenue | $50,000 | 48000 | 52000 | ... |
| Jane | Close Rate | 60% | 0.55 | 0.63 | ... |
| Bob | Calls Made | 200 | 180 | 210 | ... |

- **Who** -- team member name
- **Metric** -- metric label
- **Goal** -- target value (supports `$`, `%`, or plain number)
- Remaining columns are date/period headers with numeric values

A sample file is included at `sample_data/sample_scorecard.xlsx`.

## Quick Start

```bash
# 1. Clone the repo
git clone https://github.com/your-org/scorecard-visual-app.git
cd scorecard-visual-app

# 2. Create a virtual environment (recommended)
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Run
streamlit run app.py
```

The app opens at [http://localhost:8501](http://localhost:8501).

## Docker

```bash
docker build -t scorecard-dashboard .
docker run -p 8501:8501 scorecard-dashboard
```

## Project Structure

```
scorecard_visual_app/
  app.py               # Main Streamlit application
  requirements.txt     # Python dependencies
  Dockerfile           # Container build file
  sample_data/         # Example scorecard file
  .gitignore
  README.md
```

## License

MIT
