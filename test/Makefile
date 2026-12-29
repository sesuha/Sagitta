# Tests the finished circuit with Icarus. Tiny Tapeout's gl_test job copies the
# netlist here as gate_level_netlist.v, installs the sky130 cells and runs `make`.
# To test the source instead, run `make sim` in the folder above.
SIM := icarus
TOPLEVEL_LANG := verilog
ROOT := $(abspath $(CURDIR)/..)
CELLS := $(PDK_ROOT)/sky130A/libs.ref/sky130_fd_sc_hd/verilog
export GATES := yes
export PYTHONPATH := $(ROOT):$(ROOT)/tb
export PYTHONDONTWRITEBYTECODE := 1

COMPILE_ARGS += -DGL_TEST -DFUNCTIONAL -DUSE_POWER_PINS -DSIM -DUNIT_DELAY=\#1
VERILOG_SOURCES := $(CELLS)/primitives.v $(CELLS)/sky130_fd_sc_hd.v \
                   $(CURDIR)/gate_level_netlist.v $(CURDIR)/tb.v
TOPLEVEL := tb
COCOTB_TEST_MODULES := test_chip
include $(shell cocotb-config --makefiles)/Makefile.sim
