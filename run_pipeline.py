"""
Run the whole project with one command: download -> clean -> validate -> analyse -> charts.

    python run_pipeline.py                  # download missing data, then run notebooks 01-07
    python run_pipeline.py --refresh        # re-download all raw data first
    python run_pipeline.py --skip-download  # use the data already in data/raw

Each notebook is executed in order and saved with its outputs, so the notebooks,
cleaned data and charts in images/ always match the current code and data.
Notebook 03 ends with the data validation checks; if any fails, the pipeline stops there.
"""

import argparse
import sys
import time

import nbformat
from nbclient import NotebookClient
from nbclient.exceptions import CellExecutionError

from sp500 import config
from sp500.data import download_all

NOTEBOOKS = [
    "01_Project_Setup_And_Data_Audit.ipynb",
    "02_Data_Cleaning.ipynb",
    "03_Data_Modeling_And_Transformation.ipynb",
    "04_Exploratory_Data_Analysis.ipynb",
    "05_Risk_And_Portfolio_Analysis.ipynb",
    "06_SQL_Analysis.ipynb",
    "07_Executive_Report_And_Business_Insights.ipynb",
]


def run_notebook(name: str) -> None:
    path = config.NOTEBOOKS_DIR / name
    nb = nbformat.read(path, as_version=4)
    client = NotebookClient(
        nb,
        kernel_name="python3",
        timeout=1200,
        resources={"metadata": {"path": str(config.NOTEBOOKS_DIR)}},  # run from notebooks/
    )
    client.execute()
    nbformat.write(nb, path)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--refresh", action="store_true", help="re-download all raw data first")
    parser.add_argument("--skip-download", action="store_true", help="do not download anything")
    args = parser.parse_args()

    if not args.skip_download:
        print("== Downloading raw data")
        download_all(config.RAW_DIR, refresh=args.refresh)

    for name in NOTEBOOKS:
        print(f"== Running {name}")
        start = time.time()
        try:
            run_notebook(name)
        except CellExecutionError as error:
            print(f"\nFAILED in {name}. The notebook was not saved. Error:\n{error}")
            sys.exit(1)
        print(f"   done in {time.time() - start:.0f}s")

    print("\nPipeline complete. Notebooks, data/cleaned and images/ are up to date.")


if __name__ == "__main__":
    main()
