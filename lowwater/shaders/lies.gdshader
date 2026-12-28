shader_type spatial;
// The dark under what lies still: deep where it touches, faint as far as it reaches.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, fog_disabled, cull_disabled;
instance uniform vec4 box;          // half of what touches, half of the whole, in metres
instance uniform vec2 off;          // from the middle of the one to the middle of the other
varying vec2 at; varying float near;
float out_of(vec2 p, vec2 h, float r) { r = min(r, min(h.x, h.y)); vec2 q = abs(p) - h + r; return length(max(q, 0.0)) + min(max(q.x, q.y), 0.0) - r; }
void vertex() { at = VERTEX.xz * (box.zw + 0.08); near = smoothstep(6.5, 4.5, distance((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz, CAMERA_POSITION_WORLD)); }
void fragment() {
	float touch = smoothstep(0.022, -0.012, out_of(at - off, box.xy, 0.02)), over = smoothstep(0.075, -0.030, out_of(at, box.zw, 0.5));
	ALBEDO = vec3(0.004, 0.004, 0.007); ALPHA = near * (1.0 - (1.0 - 0.62 * touch) * (1.0 - 0.52 * over * over));
}
