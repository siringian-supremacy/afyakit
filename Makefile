.PHONY: test demo lint clean

test:
	python -m pytest -q

demo:
	python examples/demo.py

lint:
	python -m compileall -q afyakit tests examples

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
