SHELL := /bin/bash

PROJ_ROOT := $(abspath ..)
SYNOPSYS_SIM_SETUP := $(CURDIR)/synopsys_sim.setup
export SYNOPSYS_SIM_SETUP
TOP ?= tb_top
TEST ?= autotb_smoke_test
seed ?= 1
cov ?= off
xprop ?= off
fsdb ?= off

OUTPUT_DIR := $(PROJ_ROOT)/output
CSRC_DIR := $(OUTPUT_DIR)/csrc
LOG_DIR := $(OUTPUT_DIR)/log
COV_DIR := $(OUTPUT_DIR)/cov/cov.vdb
WAVE_DIR := $(OUTPUT_DIR)/wave
PARTCOMP_DIR := $(CSRC_DIR)/partitionlib
SIMV := $(CSRC_DIR)/simv

RTL_FLIST := $(CURDIR)/filelist/rtl.f
TB_FLIST := $(CURDIR)/filelist/tb.f
VHDL_FLIST := $(CURDIR)/filelist/vhdl.f
VHDL_ARGS ?= -f $(VHDL_FLIST)
RTL_ARGS ?= -f $(RTL_FLIST)
TB_ARGS ?= -f $(TB_FLIST)

VHDL_WORK_DIR := $(CURDIR)/work
RTL_WORK_DIR := $(CURDIR)/rtl_work
TB_WORK_DIR := $(CURDIR)/tb_work

VHDLAN ?= vhdlan
VLOGAN ?= vlogan
VCS ?= vcs
VERDI ?= verdi
VHDLAN_EXTRA ?=
VLOGAN_EXTRA ?=
VCS_EXTRA ?=
VCS_HOME ?=
UVM_HOME ?= $(VCS_HOME)/etc/uvm-1.2
UVM_DPI_SRC ?= $(UVM_HOME)/src/dpi/uvm_dpi.cc
NOVAS_HOME ?=
DESIGNWARE_HOME ?=
VIP_BASE ?= $(DESIGNWARE_HOME)/vip/svt
AMBA_SVT_VER ?= V-2023.09
COMMON_SVT_VER ?= U-2023.03
AMBA_SVT_ROOT ?= $(VIP_BASE)/amba_svt/$(AMBA_SVT_VER)
COMMON_SVT_ROOT ?= $(VIP_BASE)/common/$(COMMON_SVT_VER)
AMBA_SVT_INC ?= $(AMBA_SVT_ROOT)/sverilog/include
AMBA_SVT_VCS_SRC ?= $(AMBA_SVT_ROOT)/sverilog/src/vcs
COMMON_SVT_INC ?= $(COMMON_SVT_ROOT)/sverilog/include
COMMON_SVT_VCS_SRC ?= $(COMMON_SVT_ROOT)/sverilog/src/vcs
VIP_PKGS := $(AMBA_SVT_INC)/svt_apb.uvm.pkg
FSDB_PLI ?= $(if $(NOVAS_HOME),-P $(NOVAS_HOME)/share/PLI/VCS/LINUX64/novas.tab $(NOVAS_HOME)/share/PLI/VCS/LINUX64/pli.a,)

VHDLAN_OPTS := -full64 -work WORK $(VHDLAN_EXTRA)

VLOGAN_BASE := -full64 -sverilog -timescale=1ns/1ps +v2k +lint=TFIPC-L
VLOGAN_RTL_OPTS := $(VLOGAN_BASE) -work RTLLIB $(VLOGAN_EXTRA)
VLOGAN_TB_OPTS := $(VLOGAN_BASE) -ntb_opts uvm-1.2 -work TBLIB
VLOGAN_TB_OPTS += $(VLOGAN_EXTRA)
VLOGAN_TB_OPTS += +define+UVM_PACKER_MAX_BYTES=1500000
VLOGAN_TB_OPTS += +define+uvm_packer_max_bytes=1500000
VLOGAN_TB_OPTS += +incdir+$(VIP_BASE)
VLOGAN_TB_OPTS += +incdir+$(AMBA_SVT_INC) +incdir+$(AMBA_SVT_VCS_SRC)
VLOGAN_TB_OPTS += +incdir+$(COMMON_SVT_INC) +incdir+$(COMMON_SVT_VCS_SRC)
VLOGAN_TB_OPTS += +define+DEGISNWARE_INCDIR=$(DESIGNWARE_HOME)
VLOGAN_TB_OPTS += +define+DESIGNWARE_INCDIR=$(DESIGNWARE_HOME)

VCS_ELAB_OPTS := -full64 -debug_access+all -kdb
VCS_ELAB_OPTS += TBLIB.$(TOP) -liblist TBLIB+RTLLIB+WORK
VCS_ELAB_OPTS += $(UVM_DPI_SRC) -CFLAGS -DVCS
VCS_ELAB_OPTS += -Mdir=$(CSRC_DIR) -Mupdate -partcomp -partcomp_dir=$(PARTCOMP_DIR)
VCS_ELAB_OPTS += -o $(SIMV) $(VCS_EXTRA)

ifeq ($(cov),on)
VCS_ELAB_OPTS += -cm line+cond+fsm+tgl+branch+assert -cm_dir $(COV_DIR)
RUN_OPTS += -cm line+cond+fsm+tgl+branch+assert -cm_dir $(COV_DIR)
endif

ifeq ($(xprop),on)
VCS_ELAB_OPTS += -xprop=tmerge
endif

ifeq ($(fsdb),on)
VLOGAN_TB_OPTS += +define+FSDB_ON
VCS_ELAB_OPTS += $(FSDB_PLI)
RUN_OPTS += +fsdbfile+$(WAVE_DIR)/$(TEST)_$(seed).fsdb
endif

RUN_OPTS += +UVM_TESTNAME=$(TEST) +ntb_random_seed=$(seed)
RUN_OPTS += +UVM_VERBOSITY=UVM_MEDIUM
RUN_OPTS += -l $(LOG_DIR)/run_$(TEST)_$(seed).log

VERDI_OPTS := -sv +incdir+$(AMBA_SVT_INC) $(VIP_PKGS) -f $(RTL_FLIST) -f $(TB_FLIST) -top $(TOP)
ifeq ($(fsdb),on)
VERDI_OPTS += -ssf $(WAVE_DIR)/$(TEST)_$(seed).fsdb
endif

.PHONY: all com com_vhdl com_rtl com_tb elaborate run verdi clean help
all: com
	$(MAKE) run

$(CSRC_DIR) $(LOG_DIR) $(WAVE_DIR) $(OUTPUT_DIR)/cov $(VHDL_WORK_DIR) $(RTL_WORK_DIR) $(TB_WORK_DIR) $(PARTCOMP_DIR):
	mkdir -p $@

com_vhdl: $(LOG_DIR) $(VHDL_WORK_DIR)
	$(VHDLAN) $(VHDLAN_OPTS) $(VHDL_ARGS) -l $(LOG_DIR)/vhdlan_analysis.log

com_rtl: com_vhdl $(LOG_DIR) $(RTL_WORK_DIR)
	$(VLOGAN) $(VLOGAN_RTL_OPTS) $(RTL_ARGS) -l $(LOG_DIR)/vlogan_rtl_analysis.log

com_tb: com_rtl $(LOG_DIR) $(TB_WORK_DIR)
	$(VLOGAN) $(VLOGAN_TB_OPTS) -l $(LOG_DIR)/vlogan_uvm_analysis.log
	$(VLOGAN) $(VLOGAN_TB_OPTS) $(VIP_PKGS) $(TB_ARGS) -l $(LOG_DIR)/vlogan_tb_analysis.log

elaborate: com_tb $(CSRC_DIR) $(OUTPUT_DIR)/cov $(PARTCOMP_DIR)
	$(VCS) $(VCS_ELAB_OPTS) -l $(LOG_DIR)/vcs_elaboration.log
com: elaborate

run: $(WAVE_DIR) $(LOG_DIR) $(OUTPUT_DIR)/cov
	$(SIMV) $(RUN_OPTS)

verdi: $(WAVE_DIR)
	$(VERDI) $(VERDI_OPTS) &

clean:
	rm -rf $(OUTPUT_DIR) $(CURDIR)/csrc $(CURDIR)/partitionlib $(CURDIR)/simv* $(CURDIR)/urgReport $(CURDIR)/novas.* $(CURDIR)/verdiLog $(CURDIR)/*.log $(CURDIR)/*.key $(CURDIR)/*.fsdb $(CURDIR)/*.vpd $(CURDIR)/ucli.key $(CURDIR)/vc_hdrs.h $(VHDL_WORK_DIR) $(RTL_WORK_DIR) $(TB_WORK_DIR) $(CURDIR)/AN.DB $(CURDIR)/64

help:
	@echo "Targets: make com | make com_vhdl | make com_rtl | make com_tb | make elaborate"
	@echo "Targets: make run | make verdi | make clean"
	@echo "Switches: cov=on/off xprop=on/off fsdb=on/off seed=<num> TEST=<uvm_test>"
