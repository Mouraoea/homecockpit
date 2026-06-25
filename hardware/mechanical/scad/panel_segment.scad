// Partial blank face: full face_blank geometry clipped to a span_v band.
include <BOSL2/std.scad>
include <../vendor/homeracker/models/core/lib/constants.scad>
use <panel_blank.scad>

cut_side = 30.1;
cut_width = 17.2;
size_x = 150;
size_y = 240;
size_z = 2.1;
span_u = 10;
full_span_v = 16;
seg_span_v = 5;
v_offset_units = 11;
thin_axis = "z";
holes = [];
rect_holes = [];

module _clip_segment_box(hx, hy, hz, full_span_v, seg_span_v, v_offset_units, thin_axis) {
    u = BASE_UNIT;
    seg_len = seg_span_v * u;
    center_v = u * (v_offset_units + seg_span_v / 2 - full_span_v / 2);
    eps = 1;
    if (thin_axis == "z") {
        translate([0, center_v, 0])
            cube([2 * hx + eps, seg_len, 2 * hz + eps], center=true);
    } else {
        translate([0, 0, center_v])
            cube([2 * hx + eps, 2 * hy + eps, seg_len], center=true);
    }
}

module panel_segment(
    size_x,
    size_y,
    size_z,
    span_u,
    full_span_v,
    seg_span_v,
    v_offset_units,
    cut_side = 30.1,
    cut_width = 17.2,
    thin_axis = "z",
    holes = [],
    rect_holes = [],
) {
    hx = size_x / 2;
    hy = size_y / 2;
    hz = size_z / 2;

    intersection() {
        panel_blank(
            size_x,
            size_y,
            size_z,
            span_u,
            full_span_v,
            cut_side,
            cut_width,
            holes,
            rect_holes,
        );
        _clip_segment_box(hx, hy, hz, full_span_v, seg_span_v, v_offset_units, thin_axis);
    }
}

// Standalone part render (generate_face.py passes -D overrides).
panel_segment(
    size_x,
    size_y,
    size_z,
    span_u,
    full_span_v,
    seg_span_v,
    v_offset_units,
    cut_side,
    cut_width,
    thin_axis,
    holes,
    rect_holes,
);
