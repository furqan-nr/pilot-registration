#!/bin/bash
# Build a Qiskit wheel from source. Source files changed by git keep old times, so touch them first,
# or the compiler reuses the previous objects and the wheel is silently the unchanged one. Compare the two .so files.
# build_wheel.sh SRC OUTDIR TARGETDIR [cov]
export RUSTUP_TOOLCHAIN=1.89-x86_64-unknown-linux-gnu CARGO_TARGET_DIR=$3 CARGO_PROFILE_RELEASE_LTO=off CARGO_PROFILE_RELEASE_CODEGEN_UNITS=16 CARGO_INCREMENTAL=0 PATH=$HOME/.cargo/bin:$LOSS_ROOT/build/bin:$PATH
[ "$4" = cov ] && export RUSTFLAGS="-C instrument-coverage"
cd $1 && $LOSS_ROOT/build/bin/python -m pip wheel --no-deps --no-build-isolation -w $2 . > $2.log 2>&1; echo exit $? >> $2.log
