# Is it really a 15 minute walk?

CYPLAN 101, Track B, Fall 2026. Group 7 / Tim Xie, Cyrus McSwain, Berge Sievers, and Michael Xie.

We compare straight-line and walking-network access to 11 BART stations in Oakland and Berkeley, then use ACS data to describe where households without a vehicle live.

The website report can be found [here](https://pdtxie.github.io/cyplan/).

### Reproducibility

Install the Python 3.12 environment from the repository root.

```bash
uv venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt
```

The notebook can be run top to bottom, and downloads the data and runs the analysis.

### Data sources

These are also outlined in the notebook (main.ipynb).

- [BART entrances, December 2025](https://www.bart.gov/schedules/developers/geo)
- 2020–2024 ACS five-year estimates, [B01003 total population](https://api.census.gov/data/2024/acs/acs5/groups/B01003.html) and [B25044 vehicle availability](https://api.census.gov/data/2024/acs/acs5/groups/B25044.html)
- 2024 TIGER/Line [California block groups](https://www2.census.gov/geo/tiger/TIGER2024/BG/) and [California places](https://www2.census.gov/geo/tiger/TIGER2024/PLACE/)
- [BBBike Berkeley-area OpenStreetMap extract](https://download.bbbike.org/osm/bbbike/Berkeley/)
