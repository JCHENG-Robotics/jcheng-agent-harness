export PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH=src
test:
	python3 -m unittest discover -s tests -v
lint:
	python3 -m compileall -q src tests tools
	git diff --check
install:
	bash tools/install.sh "$(ENV)" "$(JAH_WHEELHOUSE)"
