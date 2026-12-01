# After final sizing, remove only import-manifest loads whose outputs are unused.
# Validate the complete native graph before any mutation. Functional cells and
# protected delay chains are excluded by ownership, exact type and connectivity.
set graph_dir $OUT/load-policy/rebuild
file mkdir $graph_dir
source $FLX_FLOW_DIR/dump_physical_pins.tcl
set command [list python3 $FLX_FLOW_DIR/scripts/rebuild_loads.py \
    --manifest $OUT/load-policy/import/load-plan.tsv \
    --pins $graph_dir/physical-pins.tsv --ports $graph_dir/primary-ports.tsv \
    --output $graph_dir/removal.json]
foreach tag {typ_nom_1p50v_25c slo_max_1p35v_-10c fas_min_1p65v_55c} {
    lappend command --library $FLX_LIB/G3SC_T5_${tag}_nldm.lib
}
puts [exec {*}$command]
set f [open $graph_dir/removal.tsv r]
gets $f header
set removed 0
while {[gets $f line] >= 0} {
    lassign [split $line "\t"] name cell pin oldnet
    set inst [dbGet -e -p top.insts.name $name]
    if {[llength $inst] != 1 || [lindex [dbGet $inst.cell.name] 0] ne $cell} {
        error "Owned load changed between validation and removal: $name"
    }
    dbSet $inst.dontTouch false
    deleteInst $name
    if {[llength [dbGet -e -p top.insts.name $name]]} {error "Owned load was not removed: $name"}
    incr removed
}
close $f
set f [open $graph_dir/completed.txt w]
puts $f "HLS_LOAD_REBUILD_REMOVED $removed"
close $f
puts "HLS_LOAD_REBUILD_REMOVED $removed"
