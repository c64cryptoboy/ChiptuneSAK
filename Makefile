.PHONY: docs lint test clean venv

docs:
	@$(MAKE) -C docs/ html

lint:
	flake8 .

test:
	python3 -m unittest discover -p "*Test.py" -v
	# @$(MAKE) -C examples python3 lechuck.py

clean:
	$(RM) -r -- docs/_build chiptunesak.egg-info build/lib/chiptunesak

venv:
	python3 -m venv venv
	./venv/bin/python -m pip install -r requirements.txt
