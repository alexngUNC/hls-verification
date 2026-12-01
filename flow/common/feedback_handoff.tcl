# Candidate policy: replace automatic loop-breaker instances with explicit
# timing cuts on surviving sink pins. No functional netlist edits or cell ECOs.
proc hls_loop_breakers {} {
    set result {}
    foreach instance [get_db insts] {
        if {[string match *cdn_loop_breaker* [get_db $instance .name]]} {
            lappend result $instance
        }
    }
    return $result
}

proc hls_feedback_sinks {net breakers visited} {
    if {$net in $visited} {error "Cycle of automatic loop breakers at $net"}
    lappend visited $net
    set result {}
    foreach load [get_db $net .loads] {
        set instance [get_db $load .inst]
        if {$instance in $breakers} {
            foreach pin [get_db $instance .pins] {
                if {[get_db $pin .direction] eq "out"} {
                    lappend result {*}[hls_feedback_sinks [get_db $pin .net] $breakers $visited]
                }
            }
        } else {
            if {[get_db $instance .base_cell.name] eq "DLY4_X1RL_T5"} {
                error "Automatic cut would suppress a protected bundled-data delay: [get_db $load .name]"
            }
            lappend result [get_db $load .name]
        }
    }
    return [lsort -unique $result]
}

proc hls_stabilize_feedback {} {
    global OUT
    set receipt [open $OUT/feedback-cuts.tsv w]
    puts $receipt "iteration\tloop_breaker\tsink_pin"
    set commands [open $OUT/feedback-cuts.tcl w]
    set cuts {}
    for {set iteration 0} {$iteration < 8} {incr iteration} {
        set breakers [hls_loop_breakers]
        if {![llength $breakers]} {
            close $receipt
            close $commands
            puts "HLS_EXPLICIT_FEEDBACK_CUTS [llength $cuts] pins; no loop-breaker instances remain"
            return
        }
        foreach instance $breakers {
            set sinks {}
            foreach pin [get_db $instance .pins] {
                if {[get_db $pin .direction] eq "out"} {
                    lappend sinks {*}[hls_feedback_sinks [get_db $pin .net] $breakers {}]
                }
            }
            if {![llength $sinks]} {error "No surviving sink for [get_db $instance .name]"}
            foreach name [lsort -unique $sinks] {
                set pins [get_pins $name]
                if {[sizeof_collection $pins] != 1} {error "Ambiguous feedback cut: $name"}
                puts $receipt "$iteration\t[get_db $instance .name]\t$name"
                if {$name ni $cuts} {
                    set_disable_timing $pins
                    puts $commands "set_disable_timing \[get_pins [list $name]\]"
                    lappend cuts $name
                }
            }
        }
        remove_cdn_loop_breaker
        # Force the timing engine to expose any remaining cycles now, before
        # handoff. Never suppress newly found cycles or discard their cells.
        report_timing -nworst 1 > $OUT/feedback-cut-iteration-$iteration.rpt
    }
    close $receipt
    close $commands
    error "Automatic loop breakers remain after eight explicit-cut iterations"
}

proc hls_assert_clean_feedback {phase} {
    global OUT
    set count [llength [hls_loop_breakers]]
    if {$count} {error "Feedback handoff changed at $phase: $count loop breakers"}
    set stream [open $OUT/feedback-handoff-stages.tsv a]
    puts $stream "$phase\t[llength [get_db insts]]\t$count"
    close $stream
    puts "HLS_CLEAN_FEEDBACK_HANDOFF $phase"
}

proc hls_write_handoff_inventory {} {
    global OUT
    set stream [open $OUT/feedback-handoff-instances.tsv w]
    puts $stream "instance\tcell"
    foreach instance [get_db insts] {
        puts $stream "[get_db $instance .name]\t[get_db $instance .base_cell.name]"
    }
    close $stream
}
