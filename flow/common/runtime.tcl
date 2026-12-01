# Run collateral from this directory, but write results to the caller's run
# directory. One tool thread by default on shared hosts; affinity is enforced
# by the launcher, independently of the tool setting.
set FLX_FLOW_DIR [file dirname [file normalize [info script]]]
set FLX_CPUS 1
if {[info exists ::env(FLX_CPUS)]} { set FLX_CPUS $::env(FLX_CPUS) }
if {![string is integer -strict $FLX_CPUS] || $FLX_CPUS < 1 || $FLX_CPUS > 4} {
    error "FLX_CPUS must be an integer from 1 through 4"
}
set OUT [file normalize ./out]
if {[info exists ::env(FLX_OUT)]} { set OUT [file normalize $::env(FLX_OUT)] }
file mkdir $OUT
if {![info exists ::env(FLX_PDK)] || $::env(FLX_PDK) eq ""} {
    error "Set FLX_PDK to the local G3SC_T5_v1.0.1 kit directory"
}
set FLX_PDK [file normalize $::env(FLX_PDK)]
set FLX_LIB $FLX_PDK/std_cells/G3SC_T5_v1.0.1/liberty
set FLX_LEF $FLX_PDK/std_cells/G3SC_T5_v1.0.1/lef
set FLX_TLEF $FLX_PDK/routing_kit/4lm_vhvh-w1p4_v1.0.1/techlef
set FLX_QRC $FLX_PDK/routing_kit/4lm_vhvh-w1p4_v1.0.1/qrcTechFile/qrcTechFile
set FLX_DRIVER BUF_X2RL_T5
set FLX_OUTPUT_LOAD_PF 0.02
set FLX_MINLOAD 1
set HLS_PURPOSE strict
if {[info exists ::env(HLS_PURPOSE)]} {set HLS_PURPOSE $::env(HLS_PURPOSE)}
if {$HLS_PURPOSE ni {strict metrics}} {error "HLS_PURPOSE must be strict or metrics"}
set HLS_MAPPING cells_g3sc.v
set HLS_FEEDBACK_PINS {c_fb/A2 l_fb/A2}
if {[info exists ::env(HLS_FEEDBACK_PINS)]} {set HLS_FEEDBACK_PINS $::env(HLS_FEEDBACK_PINS)}
set HLS_REQUIRE_DELAYS 0
set HLS_FEEDBACK_POLICY legacy
if {[info exists ::env(HLS_FEEDBACK_POLICY)]} {set HLS_FEEDBACK_POLICY $::env(HLS_FEEDBACK_POLICY)}
if {$HLS_FEEDBACK_POLICY ni {legacy explicit-cuts}} {error "Unsupported HLS_FEEDBACK_POLICY"}
set HLS_PLACEMENT_POLICY hierarchy-guides
if {[info exists ::env(HLS_PLACEMENT_POLICY)]} {set HLS_PLACEMENT_POLICY $::env(HLS_PLACEMENT_POLICY)}
if {$HLS_PLACEMENT_POLICY ni {hierarchy-guides ungrouped}} {error "Unsupported HLS_PLACEMENT_POLICY"}
set HLS_LOAD_POLICY incremental
if {[info exists ::env(HLS_LOAD_POLICY)]} {set HLS_LOAD_POLICY $::env(HLS_LOAD_POLICY)}
if {$HLS_LOAD_POLICY ni {incremental rebuild-final reconcile-final}} {error "Unsupported HLS_LOAD_POLICY"}
set HLS_UTILIZATION 0.70
if {[info exists ::env(HLS_UTILIZATION)]} {set HLS_UTILIZATION $::env(HLS_UTILIZATION)}
if {![string is double -strict $HLS_UTILIZATION] || $HLS_UTILIZATION < 0.10 || $HLS_UTILIZATION > 0.85} {
    error "HLS_UTILIZATION must be between 0.10 and 0.85"
}
set HLS_UNUSED_INPUTS {}
if {[info exists ::env(HLS_UNUSED_INPUTS)]} {set HLS_UNUSED_INPUTS $::env(HLS_UNUSED_INPUTS)}
if {[info exists ::env(HLS_REQUIRE_DELAYS)]} {set HLS_REQUIRE_DELAYS $::env(HLS_REQUIRE_DELAYS)}
if {[info exists ::env(FLX_MINLOAD)]} { set FLX_MINLOAD $::env(FLX_MINLOAD) }
if {$FLX_MINLOAD ni {0 1}} { error "FLX_MINLOAD must be 0 or 1" }
if {!$FLX_MINLOAD && $HLS_LOAD_POLICY ne "incremental"} {error "Reconstruction requires minimum loading enabled"}
puts "FLX_RUNTIME cpus=$FLX_CPUS out=$OUT"
