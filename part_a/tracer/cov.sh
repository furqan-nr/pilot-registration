#!/bin/bash
# cov.sh BASE SITE-ID : construction only, then all live items, two processes
cd /work/suite; v=$1; id=$2; S=b/site_${v}_$id; C=/work/repos/cart1
export PYTHONHASHSEED=0 RAYON_NUM_THREADS=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 QISKIT_IN_PARALLEL=TRUE QISKIT_NUM_PROCS=2 PYTHONPATH=$PWD/$S:/work/repos/r4:$C/cart/src:$C/obsaware/src
T=/root/.rustup/toolchains/1.89-x86_64-unknown-linux-gnu/lib/rustlib/x86_64-unknown-linux-gnu/bin
[ -f runs/items_$v.json ] || python3 -c "
import sys,json; sys.path.insert(0,'.'); from reach_common import *; json.dump(items('$v')[0],open('runs/items_$v.json','w'))"
for m in build run; do rm -f runs/cov_${v}_${id}_$m.*
 for k in 0 1; do LLVM_PROFILE_FILE=runs/cov_${v}_${id}_$m.$k.profraw v/$v/bin/python cov5.py --items runs/items_$v.json --part $k/2 --mode $m & done; wait
 $T/llvm-profdata merge -sparse runs/cov_${v}_${id}_$m.*.profraw -o runs/cov_${v}_${id}_$m.profdata; done
echo COV $v $id DONE
