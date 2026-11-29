# RailSem -- refinement-checked semantics for payment-rail adapters.

PY  ?= ./.venv/bin/python
PIP ?= ./.venv/bin/pip

.PHONY: help setup experiments tables figures paper arxiv test verify check-paper check-docs reproduce clean distclean

help:
	@grep -E '^[a-z-]+:.*?##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/' | column -t -s "$$(printf '\t')"

.venv:
	python3 -m venv .venv
	$(PIP) install -q --upgrade pip
	$(PIP) install -q -r requirements.txt

# HoldSpec is fetched by commit and its profiles.py is hash-checked on every
# import (src/railsem/_p4.py). This target used to prefer a sibling checkout at
# ../holdspec whenever one existed, which made the declared version advisory:
# v1.0.0's results came from whatever commit was checked out next door. A
# sibling is now used only when named in RAILSEM_HOLDSPEC_SRC, and is held to
# the same pin.
vendor/holdspec:
	$(PY) -c "import sys; sys.path.insert(0,'src'); from railsem._p4 import clone_p4; clone_p4()"
	$(PY) -c "import sys; sys.path.insert(0,'src'); from railsem._p4 import ensure_p4, P4_VERSION, P4_COMMIT; ensure_p4(); print(f'HoldSpec v{P4_VERSION} at {P4_COMMIT[:12]}, profiles.py hash verified')"

setup: .venv vendor/holdspec ## venv, and fetch HoldSpec at its pinned commit

experiments: setup ## run E1-E5
	$(PY) experiments/e1_refinement.py
	$(PY) experiments/e2_synthesis.py
	$(PY) experiments/e3_timing.py
	$(PY) experiments/e4_renaming.py
	$(PY) experiments/e5_granularity.py

tables: ## regenerate every table the paper inputs, from results/ and the machines
	$(PY) scripts/emit_corpus_table.py
	$(PY) scripts/emit_provenance_table.py
	$(PY) scripts/emit_result_tables.py

figures: ## regenerate every figure from results/
	$(PY) figures/make_figures.py

# -g forces a full rebuild: a stale .aux can hide an undefined reference.
paper: figures tables ## build the PDF
	cd paper && latexmk -pdf -g -interaction=nonstopmode -halt-on-error railsem.tex

arxiv: paper ## build the arXiv archive and compile it standalone from the extracted tarball
	$(PY) scripts/make_arxiv.py

test: setup ## unit tests
	$(PY) -m pytest tests/

verify: ## claims, taxonomy invariants, provenance and pin, generated tables, prose numbers
	$(PY) scripts/verify_claims.py
	$(PY) scripts/check_provenance.py
	$(PY) scripts/emit_corpus_table.py --check
	$(PY) scripts/emit_provenance_table.py --check
	$(PY) scripts/emit_result_tables.py --check
	$(PY) scripts/check_prose_numbers.py

check-paper: ## LaTeX logs, standalone arXiv build, metadata counts, abstract
	$(PY) scripts/check_paper.py

check-docs: ## (network) re-fetch provider pages; every stored quotation must still appear
	$(PY) scripts/check_doc_quotes.py

reproduce: distclean setup experiments tables figures paper test verify arxiv check-paper ## clean-room end to end
	@echo
	@echo "reproduction complete -- results/ figures/ paper/railsem.pdf"

clean:
	rm -rf paper/*.aux paper/*.log paper/*.out paper/*.fls paper/*.fdb_latexmk
	find . -name __pycache__ -type d -prune -exec rm -rf {} +

distclean: clean
	rm -f results/*.json figures/*.pdf paper/railsem.pdf paper/*_table.tex paper/arxiv_build_report.json
