shader_type spatial;
// Old window glass: clear when you look straight through it, sky when you don't, dirty in the corners.
render_mode blend_mix, unshaded, depth_draw_never, cull_disabled, shadows_disabled;
#include "paint.gdshaderinc"
varying vec3 wp; varying vec3 wn;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz); }
void fragment() {
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz; vec3 v = normalize(eye - wp); vec3 n = normalize(wn + 0.012 * sin(wp.yzx * 17.0 + wp.zxy * 9.0)); float c = abs(dot(n, v));
	vec3 r = reflect(-v, n); vec2 q = abs(fract(UV * 2.0) - 0.5) * 2.0;                     // four lights to a window
	float fr = 0.05 + 0.85 * pow(max(1.0 - c, 0.0), 4.0); float dirt = 0.05 + 0.22 * smoothstep(1.25, 1.95, q.x + q.y);
	vec3 sky = sky_color(normalize(vec3(r.x, abs(r.y) + 0.03, r.z)), 2.0); float a = clamp(fr + dirt, 0.0, 0.95);
	ALBEDO = (sky * fr + sky * vec3(0.30, 0.29, 0.26) * dirt) * g_out / a; ALPHA = a;
}
