# ============================================================================
# innovus_pnr.tcl  -- place & route (Cadence Innovus)
#   gate netlist -> floorplan -> power -> place -> CTS -> route -> signoff -> GDS
#   run (from flow/, after genus_flex_ic.tcl):
#         innovus -batch -files innovus_pnr_new.tcl   (or source in the Innovus shell)
#   FLX_TOP selects the design (default Pipeline, i.e. examples/acc);
#   it must match the top Genus wrote to out/<Top>_syn.v.
#
#   The design is a clockless flaxc QDI netlist (see constraints.sdc): there
#   is no CTS, and timing-driven steps only see the port-to-port max_delay
#   budget. Every gate Genus delivered is dontTouch sizeOk: Innovus may
#   resize and buffer, but never restructure the handshake logic.
#
#   After this finishes, run the external signoff step:
#       ./run_lvs.sh <Top>        (v2lvs + Calibre LVS)
# ----------------------------------------------------------------------------
# Paths/filenames below are set for the Pragmatic FlexIC Platform Gen 3
# gen3-alni-acp v1.0.0-rc2 PDK + G3SC_T5 v1.0.1 standard cell / routing kit.
#
# This is a fundamentally different process from a conventional bulk-CMOS
# node: IGZO is a unipolar (n-type only) TFT technology on an insulating
# polyimide substrate -- there are no wells, no well taps, and no bulk/well
# ties. Several ARM/TSMC-kit steps below (well biasing, well-tap insertion,
# antenna-diode insertion, designer-applied metal fill) simply do not apply
# here and have been removed rather than re-pointed -- see the DRM citations
# inline at each spot.
# ============================================================================

source [file join [file dirname [file normalize [info script]]] runtime.tcl]

set TOP [expr {[info exists ::env(FLX_TOP)] ? $::env(FLX_TOP) : "Pipeline"}]
file mkdir $OUT/reports

set LEF_PATH $FLX_LEF
set TLEF_PATH $FLX_TLEF
set GDS_DIR $FLX_PDK/std_cells/G3SC_T5_v1.0.1/gds
if {![info exists ::env(FLX_STREAM_MAP)] || $::env(FLX_STREAM_MAP) eq ""} {
    error "Set FLX_STREAM_MAP to the platform's Innovus streamOut.map"
}
set MAP_FILE [file normalize $::env(FLX_STREAM_MAP)]

# ============================================================================
# 1) DESIGN IMPORT  (netlist + LEF + MMMC)
# ============================================================================

set init_verilog   $OUT/${TOP}_syn_apr.v
set init_top_cell  $TOP
set init_lef_file  [list $TLEF_PATH/tech.lef \
                         $LEF_PATH/G3SC_T5_sites.lef \
                         $LEF_PATH/G3SC_T5.lef]
set init_mmmc_file [file join $FLX_FLOW_DIR mmmc.tcl]
set init_pwr_net   VDD
set init_gnd_net   VSS

setMultiCpuUsage -localCpu $FLX_CPUS
setDesignMode -process 250
init_design

# Same contract as Genus (preserve size_ok): resize/buffer only. Applied to
# the cells present at import, i.e. exactly the decomposed AL_* cells plus
# Genus's DRV buffers.
if {[catch {dbSet top.insts.dontTouch sizeOk} err]} {
    error "Cannot preserve asynchronous structure: $err"
}
set locked_delays {}
foreach inst [dbGet top.insts] {
    if {[lindex [dbGet $inst.cell.name] 0] eq "DLY4_X1RL_T5"} {
        dbSet $inst.dontTouch true
        lappend locked_delays $inst
    }
}
if {$HLS_REQUIRE_DELAYS && ![llength $locked_delays]} {error "Required physical delay cells missing"}

if {$FLX_MINLOAD} {
    set FLX_LOAD_STAGE import
    source $FLX_FLOW_DIR/minimum_load.tcl
}

# Post-route optimization auto-enables SI-aware analysis, which REQUIRES the
# on-chip-variation (OCV) timing mode -- otherwise optDesign -postRoute fails with
# IMPOPT-6080. Turn OCV on here.

setAnalysisMode -analysisType onChipVariation
# setTimingDerate -late  1.05
# setTimingDerate -early 0.95

# ============================================================================
# 2) FLOORPLAN  (aspect ratio 1.0, 70% core utilization, 15um margins)
# ============================================================================
set CORE_SITE CoreSite_T5
puts "INFO: using core site '$CORE_SITE'"
# The core ring in step 3 sits in the core-to-die margin and needs
# offset + 2*width + spacing = 2 + 8 + 1 = 11um of it; with less, addRing
# refuses (IMPPP-220) and the follow-pin rails are left floating.
set CORE_MARGIN 15
floorPlan -site $CORE_SITE -r 1.0 $HLS_UTILIZATION $CORE_MARGIN $CORE_MARGIN $CORE_MARGIN $CORE_MARGIN

# Signal routing on MT1/MT2 only. SD and GATE are the TFT layers themselves:
# the tech LEF declares them ROUTING, so NanoRoute happily ran ~1000 wires
# and GATE_MT1 vias over the cells' RES/SD shapes, and Calibre flagged every
# one (gate.g.1 GATE on RES, gate.sp.2/.sp.3/.e.3/.o.1, via1.g.2/.sp.2 VIA1 on
# or near an SD edge, sd.o.1/.sp.2, res.*, sd.ant.1). All G3SC_T5 signal pins
# are on MT1, so nothing needs the lower two layers. This also keeps the
# placer's I/O pins off GATE.
setDesignMode -bottomRoutingLayer MT1 -topRoutingLayer MT2

# ============================================================================
# 3) POWER  (rails -> rings -> stripes -> connect)
# ============================================================================
# No wells in this process (n-type-only IGZO TFT on insulating substrate, DRM
# Sec. 1.2) -- there is no VNW/VPW well-bias net and no well-tap cell in the
# G3SC_T5 library, so both are omitted (they were present, unused, in the
# ARM-kit version of this script).
proc connect_pg {} {
    globalNetConnect VDD -type pgpin -pin VDD -inst * -override
    globalNetConnect VSS -type pgpin -pin VSS -inst * -override
}

connect_pg

setTieHiLoMode -cell {TIELO_T5 TIEHI_T5}

# PG ring/stripe layers: SD and GATE form the TFT itself and are used for
# intra-cell rails/short interconnect (DRM Sec. 2.5/2.7); the DRM explicitly
# recommends confining SD-GATE routing to within/between adjacent cells and
# doing long tracks in MT1/MT2 (Sec. 4.2 Analogue considerations). So the
# global PG mesh goes on the two general routing layers, MT1 (vertical) and
# MT2 (horizontal), leaving SD/GATE free for cell-level rails/local routing.
set RING_V MT1
set RING_H MT2
set STR_V  MT1
puts "INFO: PG layers -> ring H=$RING_H V=$RING_V, stripes=$STR_V"
if {$STR_V == "SD"} {
    error "STR_V resolved to SD. Do not put PG stripes on the TFT source/drain layer."
}
# Generated PG vias. The SD follow-pin rails meet the MT1 ring sides through
# an SD-CONT-GATE-VIA1-MT1 stack, and the default viagen builds it badly: two
# CONTs with one VIA1 between them (via1.g.3: stacked CONT-VIA1 must be
# centred) on a 2um SD pad (via1.sp.2: SD must enclose VIA1 by 0.5). The
# *_STACK viarules (3.5um cut pitch) give exactly one centred CONT and one
# centred VIA1 per rail end, which passes both. MT1-MT2 must NOT use
# MT1_MT2_STACK: it draws a 2x2um VIA2, VIA2 must be exactly 1.5x1.5
# (via2.s.1; Innovus warns IMPPP-543 about the mismatch).
setViaGenMode -viarule_preference {SD_GATE_STACK GATE_MT1_STACK MT1_MT2}

addRing -nets {VDD VSS} -type core_rings -follow core \
    -layer [list top $RING_H bottom $RING_H left $RING_V right $RING_V] \
    -width 4 -spacing 1 -offset 2

# Follow-pin rails only: mixing corePin with the pad/block/secondary classes
# makes sroute route nothing at all (IMPSR-559).
sroute -connect corePin -nets {VDD VSS}

# ============================================================================
# 3b) PHYSICAL GROUPING  (one column per flaxc process instance)
# ============================================================================
# Each `inst` in the .flx top becomes one hierarchical instance (i_<name>,
# e.g. i_st1 .. i_st4 for examples/acc). Left to itself the placer
# smears the stages into each other; here each stage gets its own vertical
# column of the core, left-to-right in instance order, sized in proportion to
# its cell area, so the acc reads as a row of blocks in the layout and
# the internal channels run between neighbouring columns.
set DO_GROUPS [expr {$HLS_PLACEMENT_POLICY eq "hierarchy-guides"}]
puts "HLS_PLACEMENT_POLICY $HLS_PLACEMENT_POLICY"

# How hard the placer is held to each column:
#   fence     hard  -- nothing else may enter the box; clearest visual block
#   guide     soft  -- preferred box, the placer may spill under congestion
#   region    group must stay inside, other cells may still enter
#   softguide weakest, box computed by the placer (no coordinates used)
# guide is the default: the top-level glue (reset buffer tree, port buffers)
# belongs to no stage and must be free to sit between the columns.
set GROUP_CONSTRAINT guide

# Column order == left-to-right order in the layout.
#   {<group name> {<instance name glob patterns>}}
# Built from the top-level hierarchical instances; the single pattern "*"
# would mean "everything not claimed by an earlier group". Group names get a
# G_ prefix: an inst group may not share its name with an HInst (IMPSYC-783).
set GROUP_SPEC {}
foreach hn [lsort -dictionary [dbGet -e top.hInst.hInsts.name]] {
    lappend GROUP_SPEC [list G_$hn [list "$hn/*"]]
}
puts "INFO: process instances for grouping: [llength $GROUP_SPEC]"
set GROUP_GUTTER 4.0    ;# um of empty space between columns

proc grp_ptrs {patterns} {
    set res {}
    foreach pat $patterns {
        set p [dbGet -e -p top.insts.name $pat]
        if {$p ne "" && $p ne "0x0"} { set res [concat $res $p] }
    }
    return [lsort -unique $res]
}

proc grp_subtract {a b} {
    if {![llength $b]} { return $a }
    foreach x $b { set drop($x) 1 }
    set out {}
    foreach x $a { if {![info exists drop($x)]} { lappend out $x } }
    return $out
}

proc grp_names {ptrs} {
    set n {}
    foreach p $ptrs { lappend n [dbGet $p.name] }
    return $n
}

proc grp_area {ptrs} {
    set s 0.0
    foreach p $ptrs { set s [expr {$s + [dbGet $p.area]}] }
    return $s
}

proc grp_bbox {ptrs} {
    set x1 1e30 ; set y1 1e30 ; set x2 -1e30 ; set y2 -1e30
    foreach p $ptrs {
        set bx [dbGet $p.box]
        if {[llength $bx] == 1} { set bx [lindex $bx 0] }
        lassign $bx a b c d
        if {$a < $x1} {set x1 $a} ; if {$b < $y1} {set y1 $b}
        if {$c > $x2} {set x2 $c} ; if {$d > $y2} {set y2 $d}
    }
    if {$x2 < $x1} { return {} }
    return [list $x1 $y1 $x2 $y2]
}

proc grp_snap {v} { return [expr {round($v * 100.0) / 100.0}] }

# Filled in by the grouping pass, consumed by the post-placement report below.
array set GRP_PTRS {}
set GRP_NAMES {}

if {$DO_GROUPS} {
    set claimed {}
    set names   {}
    set areas   {}
    set total   0.0

    foreach entry $GROUP_SPEC {
        set gn   [lindex $entry 0]
        set pats [lindex $entry 1]
        if {$pats eq "*"} {
            set ptrs [grp_subtract [grp_ptrs {*}] $claimed]
        } else {
            set ptrs [grp_subtract [grp_ptrs $pats] $claimed]
        }
        if {![llength $ptrs]} {
            puts "INFO: group '$gn' matches no instances -- skipped."
            continue
        }
        set claimed [concat $claimed $ptrs]
        set a [grp_area $ptrs]
        set GRP_PTRS($gn) $ptrs
        lappend names $gn
        lappend areas $a
        set total [expr {$total + $a}]
        puts [format "INFO: group '%s': %d instances, %.1f um2 cell area" \
                  $gn [llength $ptrs] $a]
    }
    set GRP_NAMES $names

    if {[llength $names] && $total > 0.0} {
        lassign [lindex [dbGet top.fPlan.coreBox] 0] cx1 cy1 cx2 cy2
        set cw [expr {$cx2 - $cx1}]
        # Keep a little clear of the core edge so guides do not butt the
        # rails' ring connections.
        set inset  [expr {min(12.0, 0.05 * $cw)}]
        set gut    $GROUP_GUTTER
        set usable [expr {$cw - 2.0*$inset - $gut*([llength $names] - 1)}]
        if {$usable <= 0.0} {
            error "core is too narrow ([format %.1f $cw] um) for [llength $names] group columns"
        }

        set y1 [grp_snap [expr {$cy1 + $inset}]]
        set y2 [grp_snap [expr {$cy2 - $inset}]]
        set x  [expr {$cx1 + $inset}]
        set idx 1

        foreach gn $names a $areas {
            set x1 [grp_snap $x]
            set x2 [grp_snap [expr {$x + $usable * $a / $total}]]

            if {[catch {createInstGroup $gn} err]} {
                puts "WARN: createInstGroup $gn -- $err"
            }
            # Chunked: a single call with a few thousand names can overflow
            # the command-line buffer.
            set members [grp_names $GRP_PTRS($gn)]
            for {set i 0} {$i < [llength $members]} {incr i 500} {
                addInstToInstGroup $gn [lrange $members $i [expr {$i + 499}]]
            }

            set cmd_ok 1
            switch -- $GROUP_CONSTRAINT {
                fence     { set rc [catch {createFence     $gn $x1 $y1 $x2 $y2} err] }
                guide     { set rc [catch {createGuide     $gn $x1 $y1 $x2 $y2} err] }
                region    { set rc [catch {createRegion    $gn $x1 $y1 $x2 $y2} err] }
                softguide { set rc [catch {createSoftGuide $gn}                 err] }
                default   { error "unknown GROUP_CONSTRAINT '$GROUP_CONSTRAINT'" }
            }
            if {$rc} {
                set cmd_ok 0
                puts "WARN: could not apply $GROUP_CONSTRAINT to group '$gn' -- $err"
            }
            if {$cmd_ok} {
                puts [format {INFO: group '%s' -> %s column x=(%.2f %.2f) y=(%.2f %.2f)} \
                          $gn $GROUP_CONSTRAINT $x1 $x2 $y1 $y2]
            }

            # Distinct highlight colour so the columns are obvious in the GUI.
            catch { highlight $GRP_PTRS($gn) -index $idx }
            incr idx

            set x [expr {$x2 + $gut}]
        }
    } else {
        puts "WARN: no instance groups were created."
    }
}

# ============================================================================
# 4) PLACEMENT  (global place + pre-CTS opt; place I/O pins too)
# ============================================================================
# Keep every signal terminal on the left MT2 edge, crossing the vertical
# MT1 power ring on a different layer. Leave corner clearance for the
# horizontal MT2 rings. Automatic mixed-layer I/O placement previously put
# a cubic input route directly on VSS near the bottom ring.
set signal_ports {}
foreach port [dbGet top.terms.name] {
    if {$port ni {VDD VSS}} {lappend signal_ports $port}
}
if {[llength $signal_ports]} {
    lassign [lindex [dbGet top.fPlan.box] 0] die_x1 die_y1 die_x2 die_y2
    editPin -pin $signal_ports -side LEFT -layer MT2 -spreadType RANGE \
        -start [list $die_x1 [expr {$die_y1+20}]] \
        -end [list $die_x1 [expr {$die_y2-20}]] -fixedPin -snap TRACK -fixOverlap 1
}
# Reserve the power-ring margins on their own layers for PG routing only.
# Moving I/O terminals alone does not stop internal routes entering a ring.
# Signals can cross a vertical MT1 ring on MT2 and a horizontal MT2 ring on
# MT1; vias are kept inside the core. Boxes derive only from the floorplan.
lassign [lindex [dbGet top.fPlan.box] 0] dx1 dy1 dx2 dy2
lassign [lindex [dbGet top.fPlan.coreBox] 0] cx1 cy1 cx2 cy2
foreach {side layer box} [list \
    LEFT MT1 [list $dx1 $dy1 $cx1 $dy2] \
    RIGHT MT1 [list $cx2 $dy1 $dx2 $dy2] \
    BOTTOM MT2 [list $dx1 $dy1 $dx2 $cy1] \
    TOP MT2 [list $dx1 $cy2 $dx2 $dy2]] {
    createRouteBlk -name HLS_PG_RESERVE_$side -layer $layer -box $box -exceptpgnet
}
setPlaceMode -place_global_place_io_pins false
place_opt_design
addTieHiLo -cell {TIEHI_T5 TIELO_T5}

# --- where did the groups actually land? ---------------------------------
# Bounding box of each group's placed cells. Batch runs have no GUI, so this
# report is how you confirm the columns really are side by side and did not
# overlap (they will overlap if GROUP_CONSTRAINT is a soft guide and the
# placer spilled).
if {$DO_GROUPS && [llength $GRP_NAMES]} {
    set rpt $OUT/reports/group_placement.rpt
    set fh [open $rpt w]
    puts $fh [format "%-10s %8s %12s   %s" group insts area(um2) "placed bbox (x1 y1 x2 y2)"]
    foreach gn $GRP_NAMES {
        set bb [grp_bbox $GRP_PTRS($gn)]
        if {![llength $bb]} { set bb {- - - -} }
        puts $fh [format "%-10s %8d %12.1f   %s" \
                      $gn [llength $GRP_PTRS($gn)] [grp_area $GRP_PTRS($gn)] $bb]
    }
    close $fh
    puts "INFO: group placement report -> $rpt"
    catch {exec cat $rpt >@ stdout}
}

# Optional PNG of the placed columns.
# gui_dump_picture is the batch-safe snapshot command (the shipped help lists
# "save snapshot in batch mode / in no gui mode" among its keywords, and PNG is
# its default format). saveGuiImage does not exist in Innovus 21.x at all, and
# dumpToGIF / createSnapshot / dumpPictures all need a real interactive window.
set DO_GUI_SNAPSHOT 0
set SNAPSHOT_SIZE {}          ;# e.g. {2000 2000} to force the pixel size
if {$DO_GUI_SNAPSHOT} {
    set img $OUT/reports/${TOP}_groups.png
    set cmd [list gui_dump_picture $img -format PNG]
    if {[llength $SNAPSHOT_SIZE] == 2} {
        lappend cmd -width  [lindex $SNAPSHOT_SIZE 0] \
                    -height [lindex $SNAPSHOT_SIZE 1]
    }
    if {[catch {eval $cmd} err]} {
        puts "INFO: no layout snapshot -- $err"
    } else {
        puts "INFO: layout snapshot -> $img"
    }
}

# ============================================================================
# 5) CLOCK TREE SYNTHESIS (CCOpt)
# ============================================================================
# Off: a flaxc design has no clock (constraints.sdc). Left in for a future
# synchronous wrapper around the asynchronous core.
set DO_CTS 0
if {$DO_CTS} {
    # *BUF* also matches BUF_*RL_T5 (resistive-load: pull-up only as fast as a
    # 27 MOhm resistor, Standard Cell Library Guide Sec. 4.2.2) and *INV*
    # matches INV_*RL_T5 -- neither is meant for clock distribution. Restrict
    # CTS to the dedicated CLKBUF_*_T5 cells and the pseudo-CMOS (PC) inverter
    # variants, which have real push-pull output stages and the "more
    # balanced output rise/fall times" the guide calls out (Sec. 4.2.3) as
    # the reason PC cells exist over RL ones.
    #
    # inverter_cells is deliberately just the X4 (strongest) variant, not
    # INV_*PC_T5: the liberty tables show INV_X1PC_T5's rise_transition floor
    # is ~143ns even at near-zero load (index_1=0.1ns, index_2=0.005pF) --
    # already exceeding a sane transition target -- so including it makes
    # every target CCOpt tries "too low" (IMPCCOPT-1013), regardless of what
    # CCOpt would actually have picked. This design is posedge-only, so CCOpt
    # may not need an inverter at all; X4 is here only as a capable fallback.
    set_ccopt_property buffer_cells   [dbGet head.libCells.name CLKBUF_*]
    set_ccopt_property inverter_cells [dbGet head.libCells.name INV_*_T5]
    create_ccopt_clock_tree_spec
    ccopt_design
    optDesign -postCTS -hold
}

# ============================================================================
# 6) ROUTING  (timing-driven NanoRoute) + post-route opt
# ============================================================================
connect_pg                        ;# re-tie wells of any opt-inserted cells (NRIG-34)

sroute -nets {VDD VSS} \
    -connect corePin \
    -allowJogging 0 \
    -allowLayerChange 1

setNanoRouteMode -routeWithTimingDriven true -routeWithSiDriven true
# Antenna fix-up: the G3SC_T5 library has no antenna-diode cell, so diode
# insertion is not available here (unlike the ARM kit). drouteFixAntenna still
# fixes what it can via jumper/layer-hopping; anything left is reported below
# and must be resolved per DRM Sec. 2.23/4.13 (SD-GATE overlap decoupling or
# an MT1/MT2 jumper to the highest available layer before the TFT terminal).
setNanoRouteMode -drouteFixAntenna true
# A single VIA2 between two MT wires is a "recommended" violation
# (via2.g.2r); tech.lef ships double-cut MT1_MT2_2CUT_* vias, use them.
setNanoRouteMode -drouteUseMultiCutViaEffort high
routeDesign
optDesign -postRoute -setup -hold
if {$FLX_MINLOAD} {
    # Sizing/buffering can invalidate an import-time load plan. The optional
    # reconstruction removes only validated flow-owned dummy loads first.
    puts "HLS_LOAD_POLICY $HLS_LOAD_POLICY"
    if {$HLS_LOAD_POLICY eq "reconcile-final"} {
        source $FLX_FLOW_DIR/reconcile_loads.tcl
    } else {
        if {$HLS_LOAD_POLICY eq "rebuild-final"} {source $FLX_FLOW_DIR/rebuild_loads.tcl}
        set FLX_LOAD_STAGE postroute
        source $FLX_FLOW_DIR/minimum_load.tcl
    }
    # No optimizer runs after planning. Final graph/electrical/replay checks
    # still gate acceptance; retained loads remain at their existing locations.
    if {$HLS_LOAD_POLICY ne "reconcile-final" || $hls_reconcile_added > 0} {
        ecoPlace -fixPlacedInsts true
    }
}
connect_pg                        ;# and again after post-route opt inserts cells
sroute -nets {VDD VSS} \
  -connect {corePin floatingStripe blockPin padPin padRing} \
  -allowJogging 1 \
  -allowLayerChange 1
set FILLER_CELLS [dbGet head.allCells.name FILL*_T5]
addFiller -cell $FILLER_CELLS -prefix FILLER
ecoRoute
# Post-route via optimization: swap single cuts for the double-cut
# MT1_MT2_2CUT_* vias where they fit (via2.g.2r, "multiple vias recommended").
routeDesign -viaOpt
# Global cleanup after late load insertion and via optimization. No net-specific ECO.
ecoRoute -fix_drc

# ============================================================================
# 6b) METAL FILL
# ============================================================================
# Deliberately NOT run here. The DRM states twice, explicitly, that designers
# must not apply their own metal fill patterns: "Designers should not apply
# their own metal fill patterns to increase layer density. The use of all
# dummy fill layers is reserved for Pragmatic" (Sec. 1.7, restated Sec. 4.9).
# Pragmatic's own fill algorithm is applied during mask data prep on the
# dedicated *FILL GDS purpose layers (Sec. 1.7). Density compliance on our
# side is via the FILL*_T5/FILLCAP*_T5 standard-cell fillers added in step 6
# above (which also satisfy [SD.D.*]/[GATE.D.*]/[MT1.D.*]/[MT2.D.*] locally),
# not via setMetalFill/addMetalFill shape insertion on the routing layers.

# ============================================================================
# 7) FINISHING  (extraction)
# ============================================================================
set DO_EXTRACT 1
if {$DO_EXTRACT} {
    setExtractRCMode -engine postRoute -effortLevel high
    extractRC
}

# ============================================================================
# 8) IN-TOOL SIGNOFF CHECKS  (DRC + connectivity + antenna; timing w/ extraction)
#    These are Innovus's own checks -- quick sanity before the real Calibre
#    signoff. Fix VDD/VSS opens and gross DRCs HERE first; Calibre runs on the
#    streamed GDS and its errors are much harder to trace back.
# ============================================================================
verifyConnectivity -type all -report $OUT/reports/conn_gen3.rpt
verify_drc                    -report $OUT/reports/drc_gen3.rpt
verifyProcessAntenna -reportfile $OUT/reports/antenna_post_gen3.rpt

if {$DO_EXTRACT} {
    timeDesign -postRoute -outDir $OUT/reports/timeReports
    # Workload power is measured separately after routed functional replay.
}

# ============================================================================
# 9) OUTPUTS
#    9a) functional netlist + design DB + SPEF/SDF
#    9b) LVS netlist  (physical cells + PG included -> feeds v2lvs -> CDL)
#    9c) GDS streamout (merged with std-cell GDS -> feeds Calibre DRC/LVS)
# ============================================================================

# --- 9a) plain netlist / db / parasitics ------------------------------------
foreach inst $locked_delays {
    if {[lindex [dbGet $inst.cell.name] 0] ne "DLY4_X1RL_T5"} {error "Protected physical delay changed"}
}
saveNetlist $OUT/${TOP}_gen3_pnr.v -includePhysicalCell {TIEHI_T5 TIELO_T5}
saveDesign  $OUT/${TOP}_gen3.enc
if {$DO_EXTRACT} {
    rcOut -spef $OUT/${TOP}_gen3.spef
    write_sdf -view AV_typical -recompute_delay_calc $OUT/${TOP}_gen3_pnr.sdf
}

# --- 9b) LVS netlist ---------------------------------------------------------
# LVS compares layout devices vs. this netlist, so it must contain EVERYTHING
# physically in the GDS that has devices: tiehi/tielo cells and decap-style
# (FILLCAP) fillers. Plain FILL*_T5 fillers with no devices are harmless
# either way. G3SC_T5 has no welltap/antenna-diode/endcap cells to add (see
# note at the top of this file). -excludeLeafCell keeps it at std-cell level
# (v2lvs expands to transistors using the library CDL). -includePowerGround
# writes VDD/VSS connections, which LVS needs for supply connectivity.
set LVS_PHYS_CELLS [concat \
    [dbGet -e head.allCells.name FILL*_T5] \
    [dbGet -e head.allCells.name TIEHI_T5] \
    [dbGet -e head.allCells.name TIELO_T5]]
set LVS_PHYS_CELLS [lsort -unique $LVS_PHYS_CELLS]
puts "INFO: LVS netlist physical cells: $LVS_PHYS_CELLS"

saveNetlist $OUT/${TOP}_lvs.v \
    -excludeLeafCell \
    -includePowerGround \
    -includePhysicalCell $LVS_PHYS_CELLS

# --- 9c) GDS streamout --------------------------------------------------------
# -units MUST match the tech LEF database units (tech.lef: DATABASE MICRONS
# 1000) -- a mismatch here scales/breaks everything downstream in Calibre.
# -mode ALL keeps geometry + pin text labels; Calibre LVS uses the text labels
# to name ports/nets, so make sure the map file maps text layers too.
# NOTE: Innovus streams the floorplan die area out as GDS layer 150/datatype 5
# (BOUND per the map file), NOT as CHIPOUTLINE (153/5) -- step 9d adds that.
set GDS_UNITS 1000            ;# DBU per um (1 nm), shared with step 9d
set STD_GDS_FILES [glob $GDS_DIR/*.gds]
streamOut   $OUT/${TOP}_gen3.gds \
            -mapFile $MAP_FILE \
            -merge   $STD_GDS_FILES \
            -units $GDS_UNITS -mode ALL

# --- 9d) CHIPOUTLINE (DRM 2.19) ---------------------------------------------
# CHIPOUTLINE (153/5) is mandatory at chip level for tapeout. The rules in the
# PDK DRC deck (drc.cal, "CHIPOUTLINE rules"):
#   chipoutline.g.1  present at chip level
#   chipoutline.g.2  no other layer outside it
#   chipoutline.g.3  rectangular
#   chipoutline.g.4  cell origin exactly at its centre
#   chipoutline.s.1/.s.2/.s.3  area 1.0-54.0 mm2, aspect ratio <= 3.5
#   general.g.1      on a 1.0 um grid (other layers: 0.025 um)
# Innovus cannot produce this itself: the die origin is its lower-left
# corner, and a small design's die is below the 1 mm2 minimum. So the GDS
# from 9c is copied with one extra top cell, ${TOP}_chip, that places $TOP
# with its die centred on (0,0) and draws the outline rectangle around it:
# CHIP_MARGIN um clear of the die on every side, grown (same aspect ratio)
# to the minimum area if needed. Run Calibre DRC on the _chip GDS with
# ${TOP}_chip as the layout primary; the plain GDS stays for block-level LVS.
set DO_CHIPOUTLINE 1
set CHIP_MARGIN    10.0       ;# um between die edge and CHIPOUTLINE

# One GDSII record: 2-byte length, record type, data type, payload.
proc gds_rec {type dtype {payload ""}} {
    return [binary format Scc [expr {4 + [string length $payload]}] $type $dtype]$payload
}
proc gds_str {s} {
    if {[string length $s] % 2} { append s "\0" }
    return $s
}

proc add_chipoutline {in_gds out_gds top die_box margin dbu} {
    lassign $die_box dx1 dy1 dx2 dy2

    # Outline size in whole um, even so that +-W/2 stays on the 1 um grid.
    set w [expr {$dx2 - $dx1 + 2.0*$margin}]
    set h [expr {$dy2 - $dy1 + 2.0*$margin}]
    if {$w * $h < 1.0e6} {
        set s [expr {sqrt(1.0e6 / ($w * $h))}]
        set w [expr {$w * $s}]
        set h [expr {$h * $s}]
    }
    set w [expr {2 * int(ceil($w / 2.0))}]
    set h [expr {2 * int(ceil($h / 2.0))}]
    set area   [expr {double($w) * $h}]
    set aspect [expr {double(max($w, $h)) / min($w, $h)}]
    if {$area > 5.4e7 || $aspect > 3.5} {
        error [format "CHIPOUTLINE %dx%d um violates area <= 54 mm2 / aspect <= 3.5" $w $h]
    }

    # Shift that centres the die on the origin, on the 0.025 um layout grid
    # so every shape of the design stays on grid.
    set grid [expr {round(0.025 * $dbu)}]
    set ox [expr {$grid * round(-($dx1 + $dx2) / 2.0 * $dbu / $grid)}]
    set oy [expr {$grid * round(-($dy1 + $dy2) / 2.0 * $dbu / $grid)}]

    # Copy the library up to (not including) ENDLIB. On the way, collect the
    # TEXT elements of $top (pin and net labels) shifted by the placement
    # offset: Calibre LVS only reads port names from text in the layout
    # primary, so without a copy in ${top}_chip it sees 0 ports and has to
    # pair the unnamed nets of identical bit slices arbitrarily.
    set fh [open $in_gds rb]
    set data [read $fh]
    close $fh
    set pos 0
    set end -1
    set cur ""
    set in_text 0
    set texts ""
    while {$pos + 4 <= [string length $data]} {
        binary scan $data @${pos}Sucu len type
        if {$len == 0} break                     ;# zero padding after ENDLIB
        if {$type == 0x04} { set end $pos ; break }
        set rec [string range $data $pos [expr {$pos + $len - 1}]]
        if {$type == 0x06} {                     ;# STRNAME
            set cur [string trimright [string range $rec 4 end] "\0"]
        } elseif {$cur eq $top && $type == 0x0C} { ;# TEXT
            set in_text 1
            set elem $rec
        } elseif {$in_text} {
            if {$type == 0x10} {                 ;# XY: shift the anchor
                binary scan $rec @4II x y
                set rec [gds_rec 0x10 0x03 [binary format I2 [list [expr {$x + $ox}] [expr {$y + $oy}]]]]
            }
            append elem $rec
            if {$type == 0x11} {                 ;# ENDEL
                append texts $elem
                set in_text 0
            }
        }
        incr pos $len
    }
    if {$end < 0} { error "no ENDLIB record in $in_gds" }

    set now [clock seconds]
    set stamp {}
    foreach f {%Y %m %d %H %M %S} { lappend stamp [scan [clock format $now -format $f] %d] }
    set hx [expr {$w * $dbu / 2}]
    set hy [expr {$h * $dbu / 2}]

    set rec [gds_rec 0x05 0x02 [binary format S12 [concat $stamp $stamp]]]  ;# BGNSTR
    append rec [gds_rec 0x06 0x06 [gds_str ${top}_chip]]                    ;# STRNAME
    append rec [gds_rec 0x0A 0x00]                                          ;# SREF
    append rec [gds_rec 0x12 0x06 [gds_str $top]]                           ;# SNAME
    append rec [gds_rec 0x10 0x03 [binary format I2 [list $ox $oy]]]        ;# XY
    append rec [gds_rec 0x11 0x00]                                          ;# ENDEL
    append rec [gds_rec 0x08 0x00]                                          ;# BOUNDARY
    append rec [gds_rec 0x0D 0x02 [binary format S 153]]                    ;# LAYER
    append rec [gds_rec 0x0E 0x02 [binary format S 5]]                      ;# DATATYPE
    append rec [gds_rec 0x10 0x03 [binary format I10 [list \
        -$hx -$hy  $hx -$hy  $hx $hy  -$hx $hy  -$hx -$hy]]]                ;# XY
    append rec [gds_rec 0x11 0x00]                                          ;# ENDEL
    append rec $texts                                                       ;# labels
    append rec [gds_rec 0x07 0x00]                                          ;# ENDSTR
    append rec [gds_rec 0x04 0x00]                                          ;# ENDLIB

    set fh [open $out_gds wb]
    puts -nonewline $fh [string range $data 0 [expr {$end - 1}]]$rec
    close $fh
    puts [format "INFO: CHIPOUTLINE %d x %d um (%.2f mm2) around %s -> %s (top %s_chip)" \
              $w $h [expr {$area / 1.0e6}] $top $out_gds $top]
}

if {$DO_CHIPOUTLINE} {
    add_chipoutline $OUT/${TOP}_gen3.gds $OUT/${TOP}_gen3_chip.gds $TOP \
        [lindex [dbGet top.fPlan.box] 0] $CHIP_MARGIN $GDS_UNITS
}

source $FLX_FLOW_DIR/electrical_audit.tcl
if {$HLS_LOAD_POLICY eq "reconcile-final"} {
    set graph_dir $OUT/load-policy/reconcile/final
    file mkdir $graph_dir
    source $FLX_FLOW_DIR/dump_physical_pins.tcl
    puts [exec python3 $FLX_FLOW_DIR/scripts/reconcile_loads.py --verify --root $OUT --top $TOP]
}
if {$FLX_MINLOAD} {
    # A completed export is not an accepted electrical implementation.
    puts [exec python3 $FLX_FLOW_DIR/scripts/check_electrical.py $OUT --purpose $HLS_PURPOSE --require-geometry --output $OUT/electrical.json]
} else {
    puts "FLX_DIAGNOSTIC_MINLOAD_DISABLED_NO_ELECTRICAL_ACCEPTANCE"
}

puts "P&R DONE -> $OUT/${TOP}_gen3.gds"
if {$DO_CHIPOUTLINE} {
    puts "Chip-level GDS (with CHIPOUTLINE) -> $OUT/${TOP}_gen3_chip.gds"
}
puts "Next: run  ./run_lvs.sh $TOP  for Calibre LVS"

# ---------------- clean up innovus.log* / innovus.cmd* ----------------
# Innovus drops a numbered innovus.log<N>/.cmd<N> into the run directory every
# run. Copy this run's (the newest of each kind) to $OUT/logs, then delete
# them all so flow/ stays clean. The live log is still being written, so the
# copy misses only the tool's exit banner. Set CLEAN_TOOL_LOGS 0 to keep them.
set CLEAN_TOOL_LOGS 0
proc clean_tool_logs {tool keep_dir} {
    array set newest {}
    set all {}
    foreach f [glob -nocomplain -types f $tool.*] {
        if {![regexp "^$tool\\.(log|logv|cmd)\\d*\$" $f -> kind]} continue
        lappend all $f
        if {![info exists newest($kind)] || [file mtime $f] > [file mtime $newest($kind)]} {
            set newest($kind) $f
        }
    }
    if {![llength $all]} return
    file mkdir $keep_dir
    foreach kind [array names newest] {
        file copy -force $newest($kind) [file join $keep_dir $tool.$kind]
    }
    file delete -force {*}$all
    puts "INFO: kept this run's $tool logs in $keep_dir, removed [llength $all] files from [pwd]"
}
if {$CLEAN_TOOL_LOGS} { clean_tool_logs innovus $OUT/logs }
