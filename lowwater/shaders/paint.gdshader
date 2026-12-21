shader_type spatial;
render_mode ambient_light_disabled, specular_schlick_ggx, cull_back;
#include "paint.gdshaderinc"
uniform bool lake = true;
instance uniform vec4 glow_add : source_color = vec4(0.0);
varying vec3 wp; varying vec3 wn;
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	if (UV2.y > 0.001) {
		float under = smoothstep(0.3, -0.5, wp.y - g_water);
		float t = TIME * mix(1.4, 0.7, under) + wp.x * 0.7 + wp.z * 0.5;
		vec3 s = vec3(sin(t), 0.0, cos(t * 0.83)) * UV2.y * UV2.y * mix(0.05, 0.28, under);
		s.y = UV2.y * under * 0.25;
		VERTEX += (inverse(MODEL_MATRIX) * vec4(s, 0.0)).xyz; wp += s;
	}
}
void fragment() {
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz;
	vec3 n = normalize(wn);
	Paint p = paint(wp, n, eye, COLOR, UV, UV2, lake);
	ALBEDO = p.albedo; ROUGHNESS = p.rough; SPECULAR = mix(0.25, 0.5, p.wet);
	NORMAL = normalize((VIEW_MATRIX * vec4(p.normal, 0.0)).xyz);
	EMISSION = p.emit + glow_add.rgb * glow_add.a;
	if (wp.y < g_water) EMISSION += p.albedo * g_bounce * caustic(wp) * 0.7 * exp((wp.y - g_water) * 0.12) * smoothstep(0.1, 0.6, n.y + 0.3) * UV.x;
	float e = abs(wp.y - g_water - 0.03) ; if (e < 0.12) EMISSION += vec3(0.5, 0.55, 0.55) * smoothstep(0.12, 0.0, e) * smoothstep(0.45, 0.6, texture(g_noise, wp.xz * 0.9 + TIME * 0.05).g) * UV.x;
	FOG = air(wp, eye);
}
