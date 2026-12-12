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
.streamlit/
  config.toml               Streamlit theme
app/
  app.py                    Streamlit web app
  assets/                   Logo and CSS of the app
data/                       Source data files (not tracked by git)
notebooks/                  Jupyter notebooks
outputs/                    Generated results
  analysis/                 Analysis report (Excel, not tracked by git)
  consolidated/             Consolidated dataset (Excel, not tracked by git)
  graphs/                   Graphs (PNG)
scripts/
  download_data.py          Downloads the source data
  Metrocare_analysis.py     Exploration version of the analysis (cells)
  Metrocare_functions.py    Analysis pipeline organised in functions
src/group1_metrocare/       Python package source
tests/
  test_pipeline.py          Unit tests of the pipeline
Makefile                    Shortcuts for the commands below
```

## Requirements

- Python 3.12 or newer
- [uv](https://docs.astral.sh/uv/)
- `make` (optional, for the shortcuts)

## Installation

Clone the repository and install the project dependencies:

```bash
git clone https://github.com/emlyon-hids-python-2026/group1_metrocare.git
cd group1_metrocare
uv sync
```

## Quick Start

All commands run from the repository root:

```bash
make install    # install dependencies
make data       # download the data into data/
make run        # run the analysis pipeline
make app        # launch the Streamlit app
make test       # run the unit tests
make lint       # check the code with ruff
```

Run `make help` to see all available commands. Without `make`, use the `uv` commands in the sections below.

## Download the Data

From the repository root:

**macOS / Linux**

```bash
uv run scripts/download_data.py
```

**Windows PowerShell**

```powershell
cd scripts
uv run download_data.py
```

The downloaded files are saved in `data/`. The download script replaces existing files with the latest versions.

## Run the Analysis

```bash
uv run scripts/Metrocare_functions.py
```

The pipeline:

1. Loads both CSV files and the Excel mapping table
2. Combines the emergency room records and adds the gender description
3. Answers the technical and business questions
4. Draws the graphs of visits per gender and per department
5. Exports everything to `outputs/`

| Output | Content |
|---|---|
| `outputs/consolidated/metrocare_final.xlsx` | Consolidated dataset (9,216 visits) |
| `outputs/analysis/metrocare_analysis.xlsx` | One sheet per question, plus a sheet with the graphs |
| `outputs/graphs/*.png` | Graphs for the presentation |

## Streamlit App

**Online:** https://metrocare-group1.streamlit.app (deployed on Streamlit Community Cloud from this repository; every push to `main` updates it)

**Locally:**

```bash
uv run streamlit run app/app.py
```

The app opens in the browser at `http://localhost:8501`. Stop it with `Ctrl + C` in the terminal.

Upload the two CSV files and the mapping table in the sidebar. The app consolidates the data, answers the business questions, shows interactive graphs, and lets you filter the visits (gender, department, year) and download the results. It accepts any number of ER parts with the same columns.

## Tests

```bash
uv run pytest
```

The tests in `tests/test_pipeline.py` check the consolidation (no line lost, missing departments, unknown gender codes) and the business answers on a small hand-made dataset.

## Main Dependencies

- pandas
- openpyxl
- matplotlib
- streamlit
- ruff
- pytest (development only)
- Jupyter / ipykernel

## Contributors

**Project Authors:**

- Bartouilh de Taillac Constance (Constance-detaillac)
- Kiritharan Kirishana (kiriously)
- Mouchlidi Ioanna (imouchlidi)

</br>
<a href="https://github.com/Constance-detaillac"><img src="https://wsrv.nl/?url=github.com/Constance-detaillac.png&w=60&h=60&fit=cover&mask=circle" width="60"/></a>
<a href="https://github.com/kiriously"><img src="https://wsrv.nl/?url=github.com/kiriously.png&w=60&h=60&fit=cover&mask=circle" width="60"/></a>
<a href="https://github.com/imouchlidi"><img src="https://wsrv.nl/?url=github.com/imouchlidi.png&w=60&h=60&fit=cover&mask=circle" width="60"/></a>


