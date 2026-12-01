# MetroCare ER Analysis

Python project for consolidating and analysing emergency room data from MetroCare Community Hospital.

Created as a group project for the Python Programming course in the HIDS programme at emlyon business school (2026).

## Dataset

The analysis combines two emergency room datasets with a mapping table:

- `HospitalER-Part1.csv`
- `HospitalER-Part2.csv`
- `Mapping_Table_Hospital.xlsx`

The analysis covers dataset structure, patient volumes, visits by gender, department referrals, patient satisfaction, and waiting times.

## Project Structure

```text
data/                 Source data files
notebooks/            Jupyter notebooks
outputs/              Generated results and visualisations
scripts/
  download_data.py    Downloads the source data
  Metrocare_analysis.py
                      Data preparation and analysis
src/group1_metrocare/ Python package source
```

## Requirements

- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/)

## Installation

Clone the repository and install the project dependencies:

```bash
git clone https://github.com/emlyon-hids-python-2026/group1_metrocare.git
cd group1_metrocare
uv sync
```

## Download the Data

From the repository root:

**macOS / Linux**

```bash
cd scripts
uv run download_data.py
cd ..
```

**Windows PowerShell**

```powershell
cd scripts
uv run download_data.py
cd ..
```

The downloaded files are saved in `data/`. The download script replaces existing files with the latest versions.

## Run the Analysis

Run the analysis script from the `scripts` directory:

```bash
cd scripts
uv run Metrocare_analysis.py
```

The script loads both CSV files and the Excel mapping table, combines the emergency room records, and performs the exploratory and business analyses.

## Main Dependencies

- pandas
- openpyxl
- matplotlib
- scikit-learn
- streamlit
- Jupyter / ipykernel

## Team

- Constance Bartouilh de Taillac – constance.bartouilh@edu.em-lyon.com
- Ioanna Mouchlidi – ioanna.mouchlidi@edu.em-lyon.com
- Kirishana Kiritharan – kirishana.kiritharan@edu.em-lyon.com


