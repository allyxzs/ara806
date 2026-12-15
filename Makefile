.PHONY: test demo grafico serve assets check clean

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara806 demo

grafico:
	./bin/ara806 grafico

serve:
	./bin/ara806 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara806 grafico /tmp/grafico-806.svg
	diff assets/grafico.svg /tmp/grafico-806.svg

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
