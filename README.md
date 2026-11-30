# MetroCare ER analysis

Python pipeline to consolidate and analyse the emergency room data of MetroCare Community Hospital.

Group project for the Python Programming course (emlyon business school, HIDS, 2026).

## Installation

```bash
git clone https://github.com/emlyon-hids-python-2026/group1_metrocare.git
cd group1_metrocare
uv sync
```

## Get the data

macOS / Linux:

```bash
cd scripts && uv run download_data.py
```

Windows (PowerShell):

```powershell
cd scripts ; uv run download_data.py
```

The files are saved in `data/` (not tracked by git).

## Team

- Constance Bartouilh de Taillac – constance.bartouilh@edu.em-lyon.com
- Ioanna Mouchlidi – ioanna.mouchlidi@edu.em-lyon.com
- Kirishana Kiritharan – kirishana.kiritharan@edu.em-lyon.com


