derive_pll_clocks
derive_clock_uncertainty

# FES: upstream's constraints here name the Cyclone V PLLs (pll, pll2) and the
# DE10's own clocks. The DE25 MiSTer shell builds both PLLs as Agilex 5 IOPLLs,
# and the reviewed constraints that stand in for these are in fes-system/fes
# config/port-sdc/mister.psx.sdc.
