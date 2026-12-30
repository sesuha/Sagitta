# make            check the model, then lint and simulate the design
# make sim        simulate the design against the Python model
# make graph      redraw docs/turn_on.svg
# make web-cpp    turn the chip into C++ for the web page, then
# make web        compile it, check it and put the page in build/site. This one
#                 needs Emscripten, so it runs in a different image: see README.md
export PYTHONPATH := $(CURDIR):$(CURDIR)/tb
export PYTHONDONTWRITEBYTECODE := 1
RTL ?= rtl/track_finder.sv
CHIP ?= src/tt_um_sesuha_sagitta.sv

.PHONY: all model lint sim graph web-cpp web clean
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

# Verilator writes the list of files to compile, so old ones in build/web are ignored.
CPP := build/web
-include $(CPP)/Vchip_classes.mk
CHIP_CPP = $(addprefix $(CPP)/,$(addsuffix .cpp,$(VM_CLASSES_FAST) $(VM_CLASSES_SLOW) $(VM_SUPPORT_FAST) $(VM_SUPPORT_SLOW))) \
           $(addprefix $(CPP)/include/,$(addsuffix .cpp,$(VM_GLOBAL_FAST) $(VM_GLOBAL_SLOW)))
web-cpp:
	mkdir -p $(CPP)/include
	verilator --cc --quiet --no-timing -O3 -Wall -sv --prefix Vchip --Mdir $(CPP) \
	    --top-module tt_um_sesuha_sagitta web/probe.vlt $(CHIP) $(RTL)
	cp -r "$$(verilator --getenv VERILATOR_ROOT)/include/." $(CPP)/include
web:
	mkdir -p build/site
	em++ -O2 -std=c++20 -include cstdint -I$(CPP) -I$(CPP)/include -I$(CPP)/include/vltstd \
	    -sMODULARIZE -sEXPORT_ES6 -sENVIRONMENT=web,node -sFILESYSTEM=0 \
	    web/chip.cpp $(CHIP_CPP) -o build/site/chip.js
	cp web/index.html web/sagitta.js docs/layout.png build/site
	python3 web/vectors.py | node web/check.js build/site

clean:
	rm -rf build
