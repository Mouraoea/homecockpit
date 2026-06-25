// Component cutouts on panel plates (holes in the thin direction).

module _cut_circle_y(a, b, r, through) {
    translate([a, 0, b])
        cylinder(h=through, r=r, center=true);
}

module _cut_circle_x(a, b, r, through) {
    translate([0, a, b])
        cylinder(h=through, r=r, center=true);
}

module _cut_circle_z(a, b, r, through) {
    translate([a, b, 0])
        cylinder(h=through, r=r, center=true);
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
