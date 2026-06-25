// Debug-only panel-local coordinate frames for assembly preview.
// Uses % modifier: visible in OpenSCAD preview, ignored for CGAL/STL export.
//
// Convention (exterior view): origin at panel up-left; +u red (right), +v lime (down).

module _debug_axis_z(length, r) {
    translate([0, 0, length / 2])
        cylinder(h=length, r=r, center=true, $fn=12);
}

module debug_panel_uv_frame(side, length = 15, r = 0.6) {
    %color("yellow", 0.95)
        sphere(r=r * 1.5, $fn=16);

    if (side == "front") {
        %color("red", 0.95) rotate([0, 90, 0]) _debug_axis_z(length, r);
        %color("lime", 0.95) rotate([180, 0, 0]) _debug_axis_z(length, r);
    } else if (side == "back") {
        %color("red", 0.95) rotate([0, -90, 0]) _debug_axis_z(length, r);
        %color("lime", 0.95) rotate([180, 0, 0]) _debug_axis_z(length, r);
    } else if (side == "left") {
        %color("red", 0.95) rotate([-90, 0, 0]) _debug_axis_z(length, r);
        %color("lime", 0.95) rotate([180, 0, 0]) _debug_axis_z(length, r);
    } else if (side == "right") {
        %color("red", 0.95) rotate([90, 0, 0]) _debug_axis_z(length, r);
        %color("lime", 0.95) rotate([180, 0, 0]) _debug_axis_z(length, r);
    } else if (side == "top") {
        %color("red", 0.95) rotate([0, 90, 0]) _debug_axis_z(length, r);
        %color("lime", 0.95) rotate([-90, 0, 0]) _debug_axis_z(length, r);
    } else if (side == "bottom") {
        %color("red", 0.95) rotate([0, -90, 0]) _debug_axis_z(length, r);
        %color("lime", 0.95) rotate([-90, 0, 0]) _debug_axis_z(length, r);
    }
}
