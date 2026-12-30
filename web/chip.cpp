// The whole chip, wrapper and pins included, for JavaScript to clock.
// Verilator turns the SystemVerilog into the Vchip class. sagitta.js drives it.
#include <emscripten/emscripten.h>
#include <pthread.h>
#include <sched.h>

#include <cerrno>

#include "Vchip.h"
#include "Vchip___024root.h"

static Vchip chip;
static int probe;

extern "C" {

// Verilator's runtime can pin threads to processor cores. Browsers have no such
// thing, and the chip runs on one thread, so these only have to say no.
int sched_getcpu() { return -1; }
int pthread_getaffinity_np(pthread_t, size_t, cpu_set_t*) { return ENOSYS; }
int pthread_setaffinity_np(pthread_t, size_t, const cpu_set_t*) { return ENOSYS; }

// One clock cycle with these input pins. Returns the output pins as they stand just
// before the rising edge: uo_out in bits 7:0, uio_out in bits 15:8.
EMSCRIPTEN_KEEPALIVE int cycle(int rst_n, int ui_in, int uio_in) {
    chip.ena = 1;
    chip.rst_n = rst_n;
    chip.ui_in = ui_in;
    chip.uio_in = uio_in;
    chip.clk = 0;
    chip.eval();
    const int pins = chip.uo_out | chip.uio_out << 8;
    const auto& r = *chip.rootp;
    probe = r.tt_um_sesuha_sagitta__DOT__u_finder__DOT__busy << 10
          | r.tt_um_sesuha_sagitta__DOT__u_finder__DOT__top_count << 7
          | r.tt_um_sesuha_sagitta__DOT__u_finder__DOT__top_start << 3
          | (r.tt_um_sesuha_sagitta__DOT__u_finder__DOT__bend & 7);
    chip.clk = 1;
    chip.eval();
    return pins;
}

// Inside the track finder during that same cycle:
// {busy, best count for this bend[2:0], its start[3:0], bend being tested[2:0]}.
EMSCRIPTEN_KEEPALIVE int inside() { return probe; }

}
