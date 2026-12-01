# Reports are evidence, not a PASS declaration. They must be parsed and combined
# with SDF coverage, functional/protocol replay and matching physical signoff.
set audit_root $OUT
if {[info exists ::env(FLX_AUDIT_OUT)]} {set audit_root [file normalize $::env(FLX_AUDIT_OUT)]}
set corner_dir $audit_root/corners
file mkdir $corner_dir
# Optimization uses slow/typical late and fast early. The read-only audit
# needs both early and late calculations at every PVT view.
set_analysis_view -setup {AV_typical AV_slow AV_fast} -hold {AV_typical AV_slow AV_fast}
setAnalysisMode -analysisType onChipVariation -checkType setup
foreach name {typical slow fast} {
    set view AV_$name
    report_timing -view $view > $corner_dir/$name-timing.rpt
    report_constraint -all_violators -late -view $view -drv_violation_type {max_transition max_capacitance} > $corner_dir/$name-max-drv.rpt
    write_sdf -view $view -recompute_delay_calc $corner_dir/$name.sdf
}
set primary [dict create]
foreach term [dbGet top.terms] {
    dict set primary [lindex [dbGet $term.name] 0] $term
}
setAnalysisMode -analysisType onChipVariation -checkType hold
foreach name {typical slow fast} {
    set view AV_$name
    report_timing -early -view $view > $corner_dir/$name-early-timing.rpt
    report_constraint -all_violators -early -view $view -drv_violation_type min_capacitance > $corner_dir/$name-mincap.rpt
    set f [open $corner_dir/$name-mincap.rpt r]
    set report [read $f]
    close $f
    set f [open $corner_dir/$name-mincap-connections.tsv w]
    puts $f "pin\trequired_pf\treported_pf\tslack_pf\tconnection\tcell\tnet"
    foreach line [split $report "\n"] {
        if {![regexp {^\s*\|\s*(\S+)\s*\|\s*([0-9.]+)\s*\|\s*([0-9.]+)\s*\|\s*([-0-9.]+)\s*\|} $line match pin required actual slack]} {continue}
        set connection UNKNOWN
        set cell ""
        set netname ""
        set terms [dbGet -e -p top.insts.instTerms.name $pin]
        if {[dict exists $primary $pin]} {
            set term [dict get $primary $pin]
            set cell EXTERNAL_DRIVER
            set netname [lindex [dbGet -e $term.net.name] 0]
            set connection PRIMARY_INPUT
            set net [lindex [dbGet -e $term.net] 0]
            if {$pin in $HLS_UNUSED_INPUTS && $net ne "" &&
                ![llength [dbGet -e $net.instTerms]] && [llength [dbGet -e $net.terms]] == 1} {
                set connection PRIMARY_UNUSED
            }
        } else {
            foreach term $terms {
                set cell [lindex [dbGet $term.inst.cell.name] 0]
                set net [lindex [dbGet -e $term.net] 0]
                set connection UNLOADED
                if {$net ne ""} {
                    set netname [lindex [dbGet $net.name] 0]
                    if {[llength [dbGet -e $net.instTerms]] > 1 || [llength [dbGet -e $net.terms]] > 0} {set connection CONNECTED}
                }
            }
        }
        puts $f "$pin\t$required\t$actual\t$slack\t$connection\t$cell\t$netname"
    }
    close $f
}
if {$FLX_MINLOAD} {
    source $OUT/load-policy/import/output-pins.tcl
    set f [open $audit_root/output-connectivity.tsv w]
    puts $f "instance\tpin\tcell\tnet\tconnection"
    foreach inst [dbGet top.insts] {
        set cell [lindex [dbGet $inst.cell.name] 0]
        set instance [lindex [dbGet $inst.name] 0]
        if {![dict exists $flx_outputs $cell]} {continue}
        foreach pin [dict get $flx_outputs $cell] {
            set term [dbGet -e -p $inst.instTerms.name $instance/$pin]
            if {[llength $term] != 1} {error "Unresolved physical output: $instance/$pin"}
            set net [lindex [dbGet -e $term.net] 0]
            set netname ""
            set connection UNLOADED
            if {$net ne ""} {
                set netname [lindex [dbGet $net.name] 0]
                if {[llength [dbGet -e $net.instTerms]] > 1 || [llength [dbGet -e $net.terms]] > 0} {set connection CONNECTED}
            }
            puts $f "$instance\t$pin\t$cell\t$netname\t$connection"
        }
    }
    close $f
}
puts "FLX_ELECTRICAL_REPORTS_DONE_NOT_FUNCTIONAL_ACCEPTANCE"
