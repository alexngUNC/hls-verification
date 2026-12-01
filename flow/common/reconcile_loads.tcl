# Preserve exact old load matches; replace only differences from the fresh plan.
set reconcile_dir $OUT/load-policy/reconcile
set graph_dir $reconcile_dir/before
file mkdir $graph_dir
source $FLX_FLOW_DIR/dump_physical_pins.tcl
set command [list python3 $FLX_FLOW_DIR/scripts/reconcile_loads.py --plan \
    --root $OUT --driver $FLX_DRIVER --output-load-pf $FLX_OUTPUT_LOAD_PF]
foreach tag {typ_nom_1p50v_25c slo_max_1p35v_-10c fas_min_1p65v_55c} {
    lappend command --library $FLX_LIB/G3SC_T5_${tag}_nldm.lib
}
puts [exec {*}$command]
proc hls_reconcile_rows {path} {
    set f [open $path r]
    gets $f header
    set rows {}
    while {[gets $f line] >= 0} {
        set row [split $line "\t"]
        if {[llength $row] != 4} {close $f; error "Malformed load action"}
        lappend rows $row
    }
    close $f
    return $rows
}
set keep [hls_reconcile_rows $reconcile_dir/keep.tsv]
set remove [hls_reconcile_rows $reconcile_dir/remove.tsv]
set add [hls_reconcile_rows $reconcile_dir/add.tsv]
# Validate every old action and every new-name collision before mutation.
foreach row [concat $keep $remove] {
    lassign $row name cell pin net
    set insts [dbGet -e -p top.insts.name $name]
    if {[llength $insts] != 1} {error "Missing owned load: $name"}
    set inst [lindex $insts 0]
    set terms [dbGet -e -p $inst.instTerms.name $name/$pin]
    if {[lindex [dbGet $inst.cell.name] 0] ne $cell || [llength $terms] != 1} {
        error "Owned load changed after planning: $name"
    }
    set term [lindex $terms 0]
    if {[lindex [dbGet -e $term.net.name] 0] ne $net} {error "Owned input net changed: $name"}
}
foreach row $add {
    lassign $row name cell pin net
    if {[llength [dbGet -e -p top.insts.name $name]]} {error "New load-name collision: $name"}
}
foreach row $remove {
    lassign $row name cell pin net
    set inst [lindex [dbGet -e -p top.insts.name $name] 0]
    dbSet $inst.dontTouch false
    deleteInst $name
    if {[llength [dbGet -e -p top.insts.name $name]]} {error "Owned load was not removed: $name"}
}
foreach row $add {
    lassign $row name cell pin net
    addInst -cell $cell -inst $name -place_status unplaced
    attachTerm $name $pin $net
    dbSet [dbGet -p top.insts.name $name].dontTouch true
}
set hls_reconcile_added [llength $add]
set marker "HLS_LOAD_RECONCILE_COMPLETED keep [llength $keep] remove [llength $remove] add [llength $add]"
set f [open $reconcile_dir/completed.txt w]
puts $f $marker
close $f
puts $marker
