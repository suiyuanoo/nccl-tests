# /home/test/nccl-tests/src/Makefile

include common.mk

# 1. Compiler configuration
NVCC := clang++
CXX  := g++

# 2. Path and Base Flags
NVCUFLAGS := -I. -I$(BUILDDIR)/include
ifneq ($(NCCL_HOME), "")
    NVCUFLAGS += -I$(NCCL_HOME)/include
endif

# 3. Compilation specific flags
COMPILE_FLAGS := $(NVCUFLAGS) -Wno-vla-cxx-extension -fpermissive -x ivcore

# 4. MPI Support
ifeq ($(MPI), 1)
    NVCUFLAGS += -DMPI_SUPPORT -I$(MPI_HOME)/include
    NVLDFLAGS += -L$(MPI_HOME)/lib -L$(MPI_HOME)/lib64 -lmpi
endif

# 5. Linker Flags (Libraries & Paths)
# --- Auto detect CoreX path (no hardcode) ---
COREX_HOME ?=

ifeq ($(COREX_HOME),)
COREX_HOME := $(shell echo $$COREX_HOME)
endif

ifeq ($(COREX_HOME),)
COREX_HOME := $(shell dirname $(shell dirname $(shell which clang++ 2>/dev/null)))
endif

ifeq ($(COREX_HOME),)
COREX_HOME := /usr/local/corex-4.4.0
endif

SYS_LIB_DIR ?= /usr/lib/x86_64-linux-gnu

NVLDFLAGS += -L$(COREX_HOME)/lib64 -L$(SYS_LIB_DIR)
LIBRARIES += nccl cudart pthread rt
NVLDFLAGS += $(LIBRARIES:%=-l%)

# --- Build Target Logic ---
BUILDDIR ?= ../build
NAME_SUFFIX ?=
DST_DIR := $(BUILDDIR)

SRC_FILES := $(wildcard *.cu)
BIN_FILES_LIST := all_reduce all_gather broadcast reduce_scatter reduce alltoall scatter gather sendrecv hypercube
BIN_FILES := $(BIN_FILES_LIST:%=${DST_DIR}/%_perf${NAME_SUFFIX})

.PHONY: build clean

build: ${BIN_FILES}

clean:
	rm -rf ${DST_DIR}

.PRECIOUS: ${DST_DIR}/%.o

${DST_DIR}/%.o: %.cu common.h util.h
	@printf "Compiling  %-35s > %s\n" $< $@
	@mkdir -p ${DST_DIR}
	$(NVCC) -o $@ $(COMPILE_FLAGS) -c $<

${DST_DIR}/timer.o: timer.cc timer.h
	@printf "Compiling  %-35s > %s\n" $< $@
	@mkdir -p ${DST_DIR}
	$(CXX) $(CXXFLAGS) -o $@ -c $<

${DST_DIR}/%_perf$(NAME_SUFFIX): ${DST_DIR}/%.o ${DST_DIR}/common$(NAME_SUFFIX).o ${DST_DIR}/util$(NAME_SUFFIX).o ${DST_DIR}/timer.o
	@printf "Linking    %-35s > %s\n" $< $@
	@mkdir -p ${DST_DIR}
	$(NVCC) -o $@ $^ $(NVLDFLAGS)
