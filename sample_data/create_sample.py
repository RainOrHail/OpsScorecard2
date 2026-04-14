"""Generate a sample scorecard Excel file for testing the dashboard."""

import pandas as pd
from pathlib import Path

data = {
    "Who": [
        "Alice Johnson", "Alice Johnson", "Alice Johnson",
        "Bob Smith", "Bob Smith", "Bob Smith",
        "Carol Lee", "Carol Lee", "Carol Lee",
    ],
    "Metric": [
        "Revenue", "Close Rate", "Calls Made",
        "Revenue", "Close Rate", "Calls Made",
        "Revenue", "Close Rate", "Calls Made",
    ],
    "Goal": [
        "$50,000", "60%", 200,
        "$50,000", "60%", 200,
        "$50,000", "60%", 200,
    ],
    "2024-07-01": [48000, 0.55, 180, 52000, 0.62, 210, 47000, 0.58, 190],
    "2024-08-01": [51000, 0.61, 195, 49000, 0.57, 185, 53000, 0.64, 220],
    "2024-09-01": [53000, 0.63, 210, 54000, 0.65, 230, 50000, 0.60, 200],
    "2024-10-01": [47000, 0.58, 170, 51000, 0.60, 205, 55000, 0.67, 215],
    "2024-11-01": [56000, 0.66, 225, 48000, 0.56, 190, 52000, 0.62, 208],
    "2024-12-01": [58000, 0.68, 240, 55000, 0.64, 235, 54000, 0.63, 212],
}

df = pd.DataFrame(data)
out = Path(__file__).parent / "sample_scorecard.xlsx"
with pd.ExcelWriter(out, engine="openpyxl") as writer:
    # Row 0 = blank header row to match expected header=1 parsing
    spacer = pd.DataFrame([[""] * len(df.columns)], columns=df.columns)
    combined = pd.concat([spacer, df], ignore_index=True)
    combined.to_excel(writer, sheet_name="Scorecard", index=False)

print(f"Created {out}")
