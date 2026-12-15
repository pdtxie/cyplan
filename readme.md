# The BART accessibility gap

Group 7, Tim Xie, Cyrus McSwain, Berge Sievers, and Michael Xie.

We compare straight-line and walking-network access to 11 BART stations in Oakland and Berkeley, then use ACS data to describe where households without a vehicle live.

Install the Python 3.12 environment from the repository root.

```bash
uv venv --python 3.12
uv pip install --python .venv/bin/python -r requirements.txt
```

Run [the notebook](notebooks/main.ipynb) from top to bottom in that environment. It downloads missing source data, runs the vehicle-availability regression, and generates the figures and cutoff summary linked from [the project page](docs/index.html).
