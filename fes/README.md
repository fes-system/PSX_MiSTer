# FES port

This fork builds PSX for the FES DE25 against the FES MiSTer shell
(fes-system/fes ADR 0011). Upstream: https://github.com/MiSTer-devel/PSX_MiSTer. The `master` branch mirrors
upstream; port work is on `fes`. Port files live under `fes/`; every edit to
an upstream file is marked `FES:` with its reason.

## Changes from upstream

- **GPU memory.** The core's `DDRAM_*` port goes on the board's FPGA-only LPDDR4
  (`ddram.toml`). In the HPS's DDR about 70% of a busy frame went on waiting,
  and Tekken lost its HUD and pieces of its fighters.
- **GPU faults.** A polygon line that starts left of the screen is drawn:
  Quartus Pro drops the sign when VHDL compares a negative integer with an
  unsigned (`rtl/gpu_poly.vhd`). GP1(01h) drops a polygon or rectangle command
  that is still waiting for parameters. One that is already drawing finishes.
- **SDRAM** (`rtl/sdram.sv`). CAS latency 3, as clk_3x is 101.6 MHz. The words
  come through the shell's `fes_sdram_capture`, in the DQ pins' own registers,
  on a fourth PLL output 7.4 ns after clk_3x (`sdram.toml`). The controller
  keeps the row, precharge and refresh times of the DE25's chips, and loads the
  extended mode register for full drive strength.
- **Clocks.** The video PLL is the core's second one (`pll2`).
  `pll_reconfig_profiles.json` gives the shell its clock sets. There is no fast
  forward: it retunes the video clock past the setting that the shell times.
  RESET, the PAL switch and the picture shape's menu bits pass through
  registers of the clock that reads them.
- **Video.** FES scales, places and deinterlaces the picture itself, so the core
  gives the shell its native picture and aspect ratio, with no `video_freak` or
  `gamma_corr`. The menu loses Scale, Black Transitions, Deinterlacing and the
  480i to 480p Hack, which needs MiSTer's framebuffer.
- **Pad.** The port declares `fes.gamepad.analog`, so both sticks, L2, R2, L3 and
  R3 reach the core. The `jn` line puts the four face buttons where a
  PlayStation pad has them. With the DualShock's light off, or on a digital
  multitap, the left stick works as the D-pad, and a direction held on the
  D-pad wins.
- **Block RAM** (`rtl/dpram.vhd`). Agilex 5 has no two-clock or mixed-width true
  dual port, so each instance names the shape it uses.
- **Quartus Pro.** Names are declared before their first use, only variables are
  assigned procedurally, registers with an initial value are at module scope,
  and the `mem` library is `work`.
- `PSX.sdc` keeps only the derives. The port's own constraints are in
  `port.sdc`, and the reviewed Design Assistant findings in `signoff.toml`.

## User-supplied files

The BIOS and the discs are not part of this repository.
