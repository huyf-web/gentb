SHELL := /bin/bash

TOP        ?= tb_top
TEST       ?= soc_smoke_test
seed       ?= 1
cov        ?= off
xprop      ?= off
fsdb       ?= off

SIM_DIR    ?= sim
BUILD_DIR  := $(SIM_DIR)/build
RUN_DIR    := $(SIM_DIR)/run
LOG_DIR    := $(SIM_DIR)/logs
COV_DIR    := $(SIM_DIR)/cov.vdb
SIMV       := $(BUILD_DIR)/simv

RTL_FLIST  := filelist/rtl.f
TB_FLIST   := filelist/tb.f

VCS        ?= vcs
VERDI      ?= verdi
NOVAS_HOME ?=
FSDB_PLI   ?= $(if $(NOVAS_HOME),-P $(NOVAS_HOME)/share/PLI/VCS/LINUX64/novas.tab $(NOVAS_HOME)/share/PLI/VCS/LINUX64/pli.a,)

UVM_OPTS   := -ntb_opts uvm-1.2
VCS_BASE   := -full64 -sverilog -timescale=1ns/1ps -debug_access+all -kdb
VCS_BASE   += +v2k +lint=TFIPC-L
VCS_BASE   += $(UVM_OPTS)
VCS_BASE   += -top $(TOP)
VCS_BASE   += -l $(LOG_DIR)/compile.log
VCS_BASE   += -Mdir=$(BUILD_DIR)/csrc -o $(SIMV)

ifeq ($(cov),on)
  VCS_BASE += -cm line+cond+fsm+tgl+branch+assert -cm_dir $(COV_DIR)
  RUN_OPTS += -cm line+cond+fsm+tgl+branch+assert -cm_dir $(COV_DIR)
endif

ifeq ($(xprop),on)
  VCS_BASE += -xprop=tmerge
endif

ifeq ($(fsdb),on)
  VCS_BASE += +define+FSDB_ON $(FSDB_PLI)
  RUN_OPTS += +fsdbfile+$(RUN_DIR)/$(TEST)_$(seed).fsdb
endif

RUN_OPTS += +UVM_TESTNAME=$(TEST)
RUN_OPTS += +ntb_random_seed=$(seed)
RUN_OPTS += +UVM_VERBOSITY=UVM_MEDIUM
RUN_OPTS += -l $(LOG_DIR)/run_$(TEST)_$(seed).log

VERDI_OPTS := -sv -f $(RTL_FLIST) -f $(TB_FLIST) -top $(TOP)
ifeq ($(fsdb),on)
  VERDI_OPTS += -ssf $(RUN_DIR)/$(TEST)_$(seed).fsdb
endif

.PHONY: all com run verdi clean help

all: com run

$(SIM_DIR) $(BUILD_DIR) $(RUN_DIR) $(LOG_DIR):
	mkdir -p $@

com: $(BUILD_DIR) $(LOG_DIR)
	$(VCS) $(VCS_BASE) -f $(RTL_FLIST) -f $(TB_FLIST)

run: $(RUN_DIR) $(LOG_DIR)
	$(SIMV) $(RUN_OPTS)

verdi: $(RUN_DIR)
	$(VERDI) $(VERDI_OPTS) &

clean:
	rm -rf $(SIM_DIR) csrc simv simv.daidir urgReport novas.* verdiLog *.log *.key *.fsdb *.vpd

help:
	@echo "Targets:"
	@echo "  make com             Compile with VCS two-step flow"
	@echo "  make run             Run compiled simulation"
	@echo "  make verdi           Open Verdi with filelists and FSDB"
	@echo ""
	@echo "Switches:"
	@echo "  cov=on/off           Enable VCS coverage"
	@echo "  xprop=on/off         Enable VCS xprop tmerge"
	@echo "  fsdb=on/off          Enable FSDB dumping"
	@echo "  seed=<num>           Set random seed"
	@echo "  TEST=<uvm_test>      Select UVM test"
