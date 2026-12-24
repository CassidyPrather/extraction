shader_type spatial;
render_mode unshaded, cull_disabled, shadows_disabled, blend_mix;
#include "paint.gdshaderinc"
varying float h; varying vec3 wp;
void vertex() { h = UV.y; wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; }
void fragment() {
	float n = texture(g_noise, vec2(UV.x * 3.0, h * 0.7 - TIME * 0.35)).r * 0.6 + texture(g_noise, vec2(UV.x * 7.0, h * 1.6 - TIME * 0.6)).g * 0.4;
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz; float rim = abs(dot(normalize(NORMAL), normalize(VIEW)));
	ALBEDO = (g_amb * 0.9 + g_bounce * 0.35) * (0.6 + 0.8 * n) * g_eyes; ALPHA = smoothstep(0.25, 0.6, n + rim * 0.35 - h * 0.25) * smoothstep(0.0, 0.5, rim) * (1.0 - h * 0.5);
	FOG = air(wp, eye);
}
