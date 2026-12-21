.PHONY: install data report test clean

install:
	python -m pip install -r requirements-dev.txt

data:
	PYTHONPATH=src python -m fin_atlas fetch
	PYTHONPATH=src python -m fin_atlas build

report: data
	PYTHONPATH=src python -m fin_atlas report

test:
	PYTHONPATH=src pytest -q

clean:
	rm -rf .pytest_cache
