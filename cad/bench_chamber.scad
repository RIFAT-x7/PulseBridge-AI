// Parametric bench coupling fixture. All dimensions are proposed millimetres.
// Measure diaphragm OD, compressed gasket, tube OD and microphone breakout before printing.
$fn = 96;
diaphragm_od = 40;
seat_width = 2;
clearance = 0.35;
cavity_depth = 7;
wall = 2.4;
tube_od = 6;
tube_length = 12;
seat_depth = 1.4;

module cup() {
    bore = diaphragm_od - 2 * seat_width;
    outer = diaphragm_od + 2 * wall;
    difference() {
        union() {
            cylinder(d=outer, h=cavity_depth + wall + seat_depth);
            translate([0,0,-tube_length]) cylinder(d=tube_od + 2 * wall, h=tube_length + wall);
        }
        translate([0,0,wall]) cylinder(d1=tube_od, d2=bore, h=cavity_depth+0.02);
        translate([0,0,wall+cavity_depth]) cylinder(d=diaphragm_od+2*clearance, h=seat_depth+0.05);
        translate([0,0,-tube_length-0.05]) cylinder(d=tube_od+2*clearance, h=tube_length+wall+0.1);
    }
}
cup();
