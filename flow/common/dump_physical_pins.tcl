# Read-only native connectivity snapshot; caller supplies graph_dir.
set f [open $graph_dir/physical-pins.tsv w]
puts $f "instance\tcell\tpin\tnet"
foreach inst [dbGet top.insts] {
    set name [lindex [dbGet $inst.name] 0]
    set cell [lindex [dbGet $inst.cell.name] 0]
    foreach term [dbGet -e $inst.instTerms] {
        set fullname [lindex [dbGet $term.name] 0]
        set pin [lindex [split $fullname /] end]
        set net [lindex [dbGet -e $term.net.name] 0]
        puts $f "$name\t$cell\t$pin\t$net"
    }
}
close $f
set f [open $graph_dir/primary-ports.tsv w]
puts $f "port\tis_input\tis_output\tnet"
foreach term [dbGet top.terms] {
    puts $f "[lindex [dbGet $term.name] 0]\t[dbGet $term.isInput]\t[dbGet $term.isOutput]\t[lindex [dbGet $term.net.name] 0]"
}
close $f
