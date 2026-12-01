# Connectivity-derived loading before placement. Outputs of added inverters
# intentionally have no consumers. They add real input capacitance, not logic.
if {![info exists FLX_LOAD_STAGE]} {error "Missing load-policy stage"}
set graph_dir $OUT/load-policy/$FLX_LOAD_STAGE
file mkdir $graph_dir
source $FLX_FLOW_DIR/dump_physical_pins.tcl
set command [list python3 $FLX_FLOW_DIR/scripts/minimum_load.py \
    --pins $graph_dir/physical-pins.tsv --ports $graph_dir/primary-ports.tsv \
    --driver $FLX_DRIVER --output-load-pf $FLX_OUTPUT_LOAD_PF \
    --output $graph_dir/load-plan.json --instance-prefix FLX_MINLOAD_${FLX_LOAD_STAGE}_]
foreach tag {typ_nom_1p50v_25c slo_max_1p35v_-10c fas_min_1p65v_55c} {
    lappend command --library $FLX_LIB/G3SC_T5_${tag}_nldm.lib
}
puts [exec {*}$command]
set f [open $graph_dir/load-plan.tsv r]
gets $f header
while {[gets $f line] >= 0} {
    lassign [split $line "\t"] name cell pin net
    if {[llength [dbGet -e -p top.insts.name $name]]} {
        error "Load instance name collision: $name"
    }
    addInst -cell $cell -inst $name -place_status unplaced
    attachTerm $name $pin $net
    dbSet [dbGet -p top.insts.name $name].dontTouch true
}
close $f
puts "FLX_MINLOAD_INSERTED"
