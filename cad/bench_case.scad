// Proposed open electronics tray and removable slip-on lid for a bench prototype.
// Parameters are millimetres. Measure actual PCB, cable bends, USB plug, SD access,
// radio keepout, gasket compression and fastening clearances before revising the part.
inside = [83, 51, 25];
wall = 2.4;
lid_clearance = 0.35;
lid_lip = 5;
cable_width = 12;
part = "tray";  // "tray" or "lid"

module tray(){
    difference(){
        cube([inside.x + 2*wall, inside.y + 2*wall, inside.z + wall]);
        translate([wall,wall,wall]) cube([inside.x,inside.y,inside.z + 0.1]);
        translate([-0.1,wall + (inside.y-cable_width)/2,inside.z-5])
            cube([wall + 0.2,cable_width,10]);
    }
}
module lid(){
    outer = [inside.x+2*wall,inside.y+2*wall];
    difference(){
        cube([outer.x + 2*(wall+lid_clearance),outer.y + 2*(wall+lid_clearance),wall+lid_lip]);
        translate([wall,wall,wall])
            cube([outer.x+2*lid_clearance,outer.y+2*lid_clearance,lid_lip+0.1]);
    }
}
if(part=="tray") tray(); else if(part=="lid") lid();
