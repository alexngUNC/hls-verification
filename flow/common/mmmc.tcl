# Three PVT views in the same 1.5V supply domain. The kit supplies one
# qrcTechFile; these are PVT/library views, not three independent RC kits.
# runtime.tcl is sourced by the parent before init_design.
set f [open $OUT/${TOP}_syn.sdc r]
set exported [read $f]
close $f
set f [open $OUT/${TOP}_corner.sdc w]
foreach line [split $exported "\n"] {
    # Genus qualifies the driver with its nominal library. Resolve the same
    # cell independently in each view; never silently lose the external driver.
    if {[string match {set_driving_cell *} [string trimleft $line]]} {
        regsub -all -- {\s+-library\s+\S+} $line {} line
    }
    puts $f $line
}
close $f
create_constraint_mode -name CM_func -sdc_files [list $OUT/${TOP}_corner.sdc]
foreach {corner tag temperature} {
    typical typ_nom_1p50v_25c 25
    slow slo_max_1p35v_-10c -10
    fast fas_min_1p65v_55c 55
} {
    create_library_set -name LS_$corner -timing [list $FLX_LIB/G3SC_T5_${tag}_nldm.lib]
    create_rc_corner -name RC_$corner -qx_tech_file $FLX_QRC -temperature $temperature
    create_delay_corner -name DC_$corner -library_set LS_$corner -rc_corner RC_$corner
    create_analysis_view -name AV_$corner -constraint_mode CM_func -delay_corner DC_$corner
}
set_analysis_view -setup {AV_typical AV_slow} -hold {AV_fast}
