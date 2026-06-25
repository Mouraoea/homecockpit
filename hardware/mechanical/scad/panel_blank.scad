// Parametric blank face panel with L-shaped connector corner cutouts and lockpin holes.
include <BOSL2/std.scad>
include <../vendor/homeracker/models/core/lib/constants.scad>
include <../vendor/homeracker/models/core/lib/lockpin.scad>
include <panel_cutouts.scad>

cut_side = 30.1;
cut_width = 17.2;
size_x = 150;
size_y = 2.1;
size_z = 120;
span_u = 10;
span_v = 8;
holes = [];
rect_holes = [];

// Corner at (sx*hx, sz*hz) on the XZ face (thin axis Y).
module _corner_cut_xz(hx, hy, hz, sx, sz, side, width) {
    eps = 0.2;
    through = 2 * hy + eps;
    translate([sx * hx - sx * side / 2, 0, sz * hz - sz * width / 2])
        cube([side, through, width], center=true);
    translate([sx * hx - sx * width / 2, 0, sz * hz - sz * side / 2])
        cube([width, through, side], center=true);
}

// Corner at (sy*hy, sz*hz) on the YZ face (thin axis X).
module _corner_cut_yz(hx, hy, hz, sy, sz, side, width) {
    eps = 0.2;
    through = 2 * hx + eps;
    translate([0, sy * hy - sy * side / 2, sz * hz - sz * width / 2])
        cube([through, side, width], center=true);
    translate([0, sy * hy - sy * width / 2, sz * hz - sz * side / 2])
        cube([through, width, side], center=true);
}

// Corner at (sx*hx, sy*hy) on the XY face (thin axis Z).
module _corner_cut_xy(hx, hy, hz, sx, sy, side, width) {
    eps = 0.2;
    through = 2 * hz + eps;
    translate([sx * hx - sx * side / 2, sy * hy - sy * width / 2, 0])
        cube([side, width, through], center=true);
    translate([sx * hx - sx * width / 2, sy * hy - sy * side / 2, 0])
        cube([width, side, through], center=true);
}

// One HR lockpin hole through the face thickness (aligned with support beam holes).
module _face_lockpin_hole_y(through) {
    rotate([90, 0, 0])
        lockpin_hole(depth=through, chamfer_top=true, chamfer_bottom=true);
}

module _face_lockpin_hole_x(through) {
    rotate([0, 90, 0])
        lockpin_hole(depth=through, chamfer_top=true, chamfer_bottom=true);
}

module _face_lockpin_hole_z(through) {
    lockpin_hole(depth=through, chamfer_top=true, chamfer_bottom=true);
}

// Perimeter lockpin holes at one-per-HR-unit along each interior frame edge.
module _lockpin_holes_y_thin(span_u, span_v, through) {
    u = BASE_UNIT;
    if (span_u > 2)
        for (i = [1 : span_u - 2]) {
            x = u * (i + 0.5 - span_u / 2);
            translate([x, 0, u * (0.5 - span_v / 2)]) _face_lockpin_hole_y(through);
            translate([x, 0, u * (span_v / 2 - 0.5)]) _face_lockpin_hole_y(through);
        }
    if (span_v > 2)
        for (j = [1 : span_v - 2]) {
            z = u * (j + 0.5 - span_v / 2);
            translate([u * (0.5 - span_u / 2), 0, z]) _face_lockpin_hole_y(through);
            translate([u * (span_u / 2 - 0.5), 0, z]) _face_lockpin_hole_y(through);
        }
}

module _lockpin_holes_x_thin(span_u, span_v, through) {
    u = BASE_UNIT;
    if (span_u > 2)
        for (i = [1 : span_u - 2]) {
            y = u * (i + 0.5 - span_u / 2);
            translate([0, y, u * (0.5 - span_v / 2)]) _face_lockpin_hole_x(through);
            translate([0, y, u * (span_v / 2 - 0.5)]) _face_lockpin_hole_x(through);
        }
    if (span_v > 2)
        for (j = [1 : span_v - 2]) {
            z = u * (j + 0.5 - span_v / 2);
            translate([0, u * (0.5 - span_u / 2), z]) _face_lockpin_hole_x(through);
            translate([0, u * (span_u / 2 - 0.5), z]) _face_lockpin_hole_x(through);
        }
}

module _lockpin_holes_z_thin(span_u, span_v, through) {
    u = BASE_UNIT;
    if (span_u > 2)
        for (i = [1 : span_u - 2]) {
            x = u * (i + 0.5 - span_u / 2);
            translate([x, u * (0.5 - span_v / 2), 0]) _face_lockpin_hole_z(through);
            translate([x, u * (span_v / 2 - 0.5), 0]) _face_lockpin_hole_z(through);
        }
    if (span_v > 2)
        for (j = [1 : span_v - 2]) {
            y = u * (j + 0.5 - span_v / 2);
            translate([u * (0.5 - span_u / 2), y, 0]) _face_lockpin_hole_z(through);
            translate([u * (span_u / 2 - 0.5), y, 0]) _face_lockpin_hole_z(through);
        }
}

module panel_blank(
    size_x,
    size_y,
    size_z,
    span_u,
    span_v,
    cut_side = 30.1,
    cut_width = 17.2,
    holes = [],
    rect_holes = [],
) {
    hx = size_x / 2;
    hy = size_y / 2;
    hz = size_z / 2;
    eps = 0.01;

    difference() {
        cube([size_x, size_y, size_z], center=true);
        if (size_y <= size_x + eps && size_y <= size_z + eps) {
            for (sx = [-1, 1], sz = [-1, 1])
                _corner_cut_xz(hx, hy, hz, sx, sz, cut_side, cut_width);
            _lockpin_holes_y_thin(span_u, span_v, 2 * hy + eps);
            component_holes_y(holes, 2 * hy + eps);
            component_rect_holes_y(rect_holes, 2 * hy + eps);
        } else if (size_x <= size_y + eps && size_x <= size_z + eps) {
            for (sy = [-1, 1], sz = [-1, 1])
                _corner_cut_yz(hx, hy, hz, sy, sz, cut_side, cut_width);
            _lockpin_holes_x_thin(span_u, span_v, 2 * hx + eps);
            component_holes_x(holes, 2 * hx + eps);
            component_rect_holes_x(rect_holes, 2 * hx + eps);
        } else {
            for (sx = [-1, 1], sy = [-1, 1])
                _corner_cut_xy(hx, hy, hz, sx, sy, cut_side, cut_width);
            _lockpin_holes_z_thin(span_u, span_v, 2 * hz + eps);
            component_holes_z(holes, 2 * hz + eps);
            component_rect_holes_z(rect_holes, 2 * hz + eps);
        }
    }
}

// Standalone part render (generate_homeracker.py passes -D overrides).
panel_blank(size_x, size_y, size_z, span_u, span_v, cut_side, cut_width, holes, rect_holes);
