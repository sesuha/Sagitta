# make            check the model, then lint and simulate the design
# make sim        simulate the design against the Python model
# make graph      redraw docs/turn_on.svg
export PYTHONPATH := $(CURDIR):$(CURDIR)/tb
export PYTHONDONTWRITEBYTECODE := 1
RTL ?= rtl/track_finder.sv
CHIP ?= src/tt_um_sesuha_sagitta.sv

.PHONY: all model lint sim graph clean
all: model lint sim

model:
	python3 -m pytest -q -p no:cacheprovider model
lint:
	verilator --lint-only --quiet -Wall -sv $(RTL)
	verilator --lint-only --quiet -Wall -sv $(CHIP) $(RTL)
sim:
	RTL=$(abspath $(RTL)) CHIP=$(abspath $(CHIP)) python3 -m pytest -q -p no:cacheprovider tb
graph:
	python3 scripts/turn_on_curve.py
clean:
	rm -rf build
