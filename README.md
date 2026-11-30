# ohtuvarasto

[![GHA_workflow_badge](https://github.com/jessicatlnn/ohtuvarasto/actions/workflows/main.yml/badge.svg)](https://github.com/jessicatlnn/ohtuvarasto/actions)

[![codecov](https://codecov.io/github/jessicatlnn/ohtuvarasto/graph/badge.svg?token=FC2BG18KVL)](https://codecov.io/github/jessicatlnn/ohtuvarasto)

## Warehouse web app

Install the project dependencies with `uv sync`, then start the application
from the repository root:

```sh
uv run flask --app src.app run
```

The app stores storages in `src/instance/warehouse.sqlite3`. Storages can be
created from the main page, where you can also add items to or take items from
each storage.
