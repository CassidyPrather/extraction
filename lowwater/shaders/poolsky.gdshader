shader_type spatial;
// The sky in the pools a street is left with. One flat sheet a street, drawn after the
// town's reflections have put their depth there, so it only lands where none of them is in
// the way: a dark alley mirrors its strip of bright sky, and a dark corner doesn't.
render_mode unshaded, blend_add, depth_draw_never, cull_back;          // it writes no depth, but says how deep it is: on the stones, so a blade of weed lying there is over it
#include "paint.gdshaderinc"
varying vec3 at;
void vertex() {
	at = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	POSITION = g_water > at.y ? vec4(2.0, 2.0, 2.0, 1.0) : PROJECTION_MATRIX * (MODELVIEW_MATRIX * vec4(VERTEX, 1.0));
}
void fragment() {
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz, v = normalize(eye - at), wp = at - v * 0.027 / max(v.y, 0.01);          // the sheet lies a little above the stones; the pool is on them
	vec2 q = (wp.xz + vec2(62.0, 98.0)) / vec2(124.0, 162.0); vec2 h = texelFetch(g_touch, ivec2(q * vec2(2480.0, 3240.0)), 0).ba;
	float on = smoothstep(0.06, 0.04, abs(wp.y + 30.0 - dot(h, vec2(65280.0, 255.0)) * 40.0 / 65535.0)) * smoothstep(0.0, -0.12, g_water - wp.y) * street(wp);          // only where there is a street to lie on. A street that has dried keeps its pools
	vec2 there = textureLod(g_touch, q, 0.0).rg; on *= smoothstep(0.35, 0.80, there.r) * there.g;          // a wall's own foot is a little too low to be mirrored; and none on a slope
	float low = basin(wp.xz, wp.y), fw = min(distance(eye, wp) * 0.0005 / max(v.y, 0.02), 0.05); on *= smoothstep(-0.001, -0.009 - fw, low);          // a finger's breadth inside the reflections' own edge
	if (on < 0.004) discard;
	float gap = clamp(at.y + 30.0 - dot(h, vec2(65280.0, 255.0)) * 40.0 / 65535.0 - 0.007 - distance(eye, at) * 0.002, 0.0, 0.05); vec4 dp = PROJECTION_MATRIX * vec4(EYE_OFFSET + (VERTEX - EYE_OFFSET) * (1.0 + gap / max(v.y, 0.01) / distance(eye, at)), 1.0); DEPTH = dp.z / dp.w;
	vec2 rip = texture(g_noise, wp.xz * 0.35 + TIME * 0.012).rg - 0.5; vec3 n = normalize(vec3(rip.x * 0.05, 1.0, rip.y * 0.05)), r = reflect(-v, n); r.y = abs(r.y);
	float fr = pow(1.0 - clamp(dot(n, v), 0.0, 1.0), 4.0); vec4 fg = air(wp, eye);
	ALBEDO = sky_with(normalize(r + vec3(0.0, 0.02, 0.0)), 2.0, 0.0) * (0.05 + 0.85 * fr) * 0.70 * on * g_out * (1.0 - fg.a); FOG = vec4(0.0);
}
