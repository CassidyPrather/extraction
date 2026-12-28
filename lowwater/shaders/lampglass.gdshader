shader_type spatial;
// The globe of a lamp: mostly what it reflects, and warm where the flame shows through it.
render_mode blend_mix, unshaded, depth_draw_never, cull_disabled, shadows_disabled;
#include "paint.gdshaderinc"
uniform float lit = 1.0;
varying vec3 wp; varying vec3 wn; varying float up;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz); up = (VERTEX.y + 0.345) / 0.16; }
void fragment() {
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz; vec3 v = normalize(eye - wp); vec3 n = normalize(wn); float c = abs(dot(n, v));
	float fr = 0.03 + 0.80 * pow(max(1.0 - c, 0.0), 3.5);
	vec3 r = reflect(-v, FRONT_FACING ? n : -n); r.y = abs(r.y) + 0.02;
	float smoke = 0.05 + 0.40 * smoothstep(0.55, 1.05, up);                         // it always smokes a little
	vec3 halo = vec3(1.0, 0.62, 0.26) * lit * (0.10 + 0.55 * pow(c, 3.0) * smoothstep(1.0, 0.25, abs(up - 0.40)));
	float a = clamp(fr + smoke * 0.55 + lit * 0.16, 0.0, 0.92);
	ALBEDO = (sky_color(normalize(r), 2.0) * fr + halo + vec3(0.02, 0.015, 0.01) * smoke) * g_out / max(a, 0.05); ALPHA = a;
}
