# RailSem -- refinement-checked semantics for payment-rail adapters.

PY  ?= ./.venv/bin/python
PIP ?= ./.venv/bin/pip

.PHONY: help setup experiments figures paper test verify reproduce clean distclean

help:
	@grep -E '^[a-z-]+:.*?##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/' | column -t -s "$$(printf '\t')"

.venv:
	python3 -m venv .venv
	$(PIP) install -q --upgrade pip
	$(PIP) install -q -r requirements.txt

vendor/holdspec:
	@if [ -d ../holdspec ]; then echo "using sibling checkout at ../holdspec"; else \
	  $(PY) -c "import sys; sys.path.insert(0,'src'); from railsem._p4 import clone_p4; clone_p4()"; fi

setup: .venv vendor/holdspec ## venv, and fetch HoldSpec for the documented profiles

experiments: setup ## run E1-E5
	$(PY) experiments/e1_refinement.py
	$(PY) experiments/e2_synthesis.py
	$(PY) experiments/e3_timing.py
	$(PY) experiments/e4_renaming.py
	$(PY) experiments/e5_granularity.py

figures: ## regenerate every figure from results/
	$(PY) figures/make_figures.py

arxiv: paper ## rebuild the arXiv submission package
	$(PY) scripts/make_arxiv.py

paper: figures ## build the PDF
	cd paper && latexmk -pdf -interaction=nonstopmode railsem.tex

test: setup ## unit tests
	$(PY) -m pytest tests/

verify: ## check every number in the paper against results/
	$(PY) scripts/verify_claims.py

reproduce: distclean setup experiments figures paper test verify ## clean-room end to end
	@echo
	@echo "reproduction complete -- results/ figures/ paper/railsem.pdf"

clean:
	rm -rf paper/*.aux paper/*.log paper/*.out paper/*.fls paper/*.fdb_latexmk
	find . -name __pycache__ -type d -prune -exec rm -rf {} +

distclean: clean
	rm -f results/*.json figures/*.pdf paper/railsem.pdf
