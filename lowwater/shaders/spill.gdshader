shader_type spatial;
// Spray standing over the dam while the valves are open.
render_mode unshaded, cull_disabled, shadows_disabled, blend_mix, depth_draw_never;
#include "paint.gdshaderinc"
uniform float open = 0.0;
varying vec3 wp;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	vec2 q = vec2(UV.x * 2.0 - 1.0, 1.0 - UV.y); float t = TIME;
	vec2 p = vec2(q.x * 0.70, q.y) * 0.16 + vec2(wp.z * 0.0004, 0.0);                     // the same scale both ways, so it billows and doesn't lick
	vec2 bend = texture(g_noise, p * 0.8 - vec2(0.0, t * 0.006)).rg - 0.5;
	float n = texture(g_noise, p + bend * 0.10 - vec2(0.0, t * 0.012)).r * 0.66 + texture(g_noise, p * 2.6 + bend * 0.16 - vec2(0.0, t * 0.034)).r * 0.34;
	float wide = 0.42 + 0.50 * q.y, body = 1.0 - smoothstep(wide * 0.15, wide, abs(q.x + bend.x * 0.9));
	float top = open * (0.80 + 0.9 * bend.y);
	float a = body * smoothstep(top, top * 0.1, q.y) * smoothstep(0.26, 0.56, n + 0.34 * (1.0 - q.y));
	ALBEDO = 1.25 * (g_amb * 0.95 + g_bounce * (0.35 + 0.55 * n) + sky_base(vec3(1.0, 0.03, 0.0)) * 0.35) * g_eyes; ALPHA = clamp(a, 0.0, 1.0) * 0.92 * smoothstep(0.0, 0.2, open);
	FOG = air(wp, (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz);
}
