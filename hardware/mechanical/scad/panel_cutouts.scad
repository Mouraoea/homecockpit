// Component cutouts on panel plates (holes in the thin direction).

module _cut_circle_y(a, b, r, through) {
    translate([a, 0, b])
        rotate([90, 0, 0])
            cylinder(h=through, r=r, center=true);
}

module _cut_circle_x(a, b, r, through) {
    translate([0, a, b])
        rotate([0, 90, 0])
            cylinder(h=through, r=r, center=true);
}

module _cut_circle_z(a, b, r, through) {
    translate([a, b, 0])
        cylinder(h=through, r=r, center=true);
}

module _cut_rect_y(a, b, w, h, angle, through) {
    translate([a, 0, b])
        rotate([0, angle, 0])
            cube([w, through, h], center=true);
}

module _cut_rect_x(a, b, w, h, angle, through) {
    translate([0, a, b])
        rotate([angle, 0, 0])
            cube([through, w, h], center=true);
}

module _cut_rect_z(a, b, w, h, angle, through) {
    translate([a, b, 0])
        rotate([0, 0, angle])
            cube([w, h, through], center=true);
}

module component_holes_y(holes, through) {
    for (hole = holes)
        _cut_circle_y(hole[0], hole[1], hole[2], through);
}

module component_holes_x(holes, through) {
    for (hole = holes)
        _cut_circle_x(hole[0], hole[1], hole[2], through);
}

module component_holes_z(holes, through) {
    for (hole = holes)
        _cut_circle_z(hole[0], hole[1], hole[2], through);
}

module component_rect_holes_y(rect_holes, through) {
    for (hole = rect_holes)
        _cut_rect_y(hole[0], hole[1], hole[2], hole[3], hole[4], through);
}

module component_rect_holes_x(rect_holes, through) {
    for (hole = rect_holes)
        _cut_rect_x(hole[0], hole[1], hole[2], hole[3], hole[4], through);
}

module component_rect_holes_z(rect_holes, through) {
    for (hole = rect_holes)
        _cut_rect_z(hole[0], hole[1], hole[2], hole[3], hole[4], through);
}
