"""python build.py  →  index.html (the app, served by GitHub Pages)

Edit data/dishes.py (the dish library) or data/foods.py (values per 100 g), then run:
    pip install -r requirements.txt && pytest -q && python build.py
"""
import json, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from fitclub.render import build, app_data
from fitclub.calc import report
from data.dishes import STATUS

if __name__ == "__main__":
    if "--data" in sys.argv:            # the page's data as JSON, for tests/test_engine.py
        print(json.dumps(app_data(), ensure_ascii=False))
        sys.exit(0)
    build()
    print(report())
    print(f"built index.html (library: {STATUS})")
