#!/bin/bash
# instrumented builds: clean and one fault at a time, per base
B=/work/suite/b; R4=/work/repos/r4; QK=/work/repos/qk; mkdir -p $B
one(){ # base id
 local s=$B/src_$1_$2 o=$B/w_$1_$2
 rm -rf $s $o; mkdir -p $s $o; git -C $QK archive $1 | tar x -C $s
 if [ $2 != clean ]; then (cd $s && git apply -R --include='crates/*' --include='qiskit/*' $R4/builds/patches/r5/$2.diff) || { echo "PATCH FAIL $2"; return; }
   grep '^+++ b/' $R4/builds/patches/r5/$2.diff | sed 's/+++ b.//' | while read f; do [ -f $s/$f ] && touch $s/$f; done; fi
 /work/bw.sh $s $o $B/t_$1 cov; rm -rf $B/site_$1_$2; mkdir -p $B/site_$1_$2; unzip -q -o $o/*.whl -d $B/site_$1_$2; echo "$1 $2 $(tail -n1 $o.log) $(sha256sum $B/site_$1_$2/qiskit/_accelerate.abi3.so | cut -c1-12)"; }
one 2.1.2 clean; one 2.1.2 14363; one 2.1.2 14765
one 2.4.2 clean; one 2.4.2 16054; rm -rf $B/t_2.1.2
one 1.4.6 clean; one 1.4.6 13634
one 2.5.2 clean; one 2.5.2 16362
echo BUILDS-DONE
