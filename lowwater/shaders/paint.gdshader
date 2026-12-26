shader_type spatial;
render_mode ambient_light_disabled, specular_schlick_ggx, cull_back;
#include "paint.gdshaderinc"
uniform bool lake = true;
instance uniform vec4 glow_add : source_color = vec4(0.0);
varying vec3 wp; varying vec3 wn;
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	// UV2.y: how far along a weed this is, in metres. Under water weed stands up
	// and sways; the lake leaves it limp. Negative means it hangs from above.
	if (abs(UV2.y) > 0.001 && abs(UV2.x - 10.0) > 0.5 && abs(UV2.x - 3.0) > 0.46 && abs(UV2.x - 13.5) > 1.96) {
		float q = abs(UV2.y), under = smoothstep(0.1, -0.7, wp.y - g_water);
		float t = TIME * mix(1.4, 0.7, under) + wp.x * 0.7 + wp.z * 0.5;
		vec3 s = vec3(sin(t), 0.0, cos(t * 0.83)) * q * mix(0.03, 0.22, under);
		if (UV2.x < 6.5) {
			if (UV2.y > 0.0) { float limp = (1.0 - under) * 0.86; s.y -= q * 0.8 * limp; s.xz += normalize(wn.xz + 1e-4) * q * 0.55 * limp; }
			else s.y += q * 1.7 * under;
		}
		VERTEX += (inverse(MODEL_MATRIX) * vec4(s, 0.0)).xyz; wp += s;
	}
}
void fragment() {
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz;
	vec3 n = normalize(wn);
	vec2 q = (wp.xz - g_boat.xz) / vec2(1.3, 3.2);              // the ferry keeps the sky off what it stands on
	float under = smoothstep(1.4, 0.3, length(q)) * smoothstep(1.3, 0.0, abs(g_boat.y - wp.y)) * 0.85;
	Paint p = paint(wp, n, eye, COLOR, UV * (1.0 - under), UV2, lake);
	ALBEDO = p.albedo; ROUGHNESS = settle(p.rough, p.normal); SPECULAR = wp.y < g_water ? 0.0 : mix(0.25, mix(0.19, 0.5, smoothstep(0.3, 0.8, abs(n.y))), p.wet);
	if (abs(UV2.x - 6.0) < 0.5) SPECULAR *= 0.25;                        // leaves are dull
	NORMAL = normalize((VIEW_MATRIX * vec4(facing(p.normal, normalize(eye - wp)), 0.0)).xyz);
	EMISSION = p.emit + glow_add.rgb * glow_add.a;
	if (wp.y < g_water) EMISSION += p.albedo * g_bounce * caustic(wp) * 0.7 * exp((wp.y - g_water) * 0.12) * smoothstep(0.1, 0.6, n.y + 0.3) * UV.x;
	float flat_ = smoothstep(0.1, 0.8, abs(n.y)), d = wp.y - g_water;          // where the lake laps
	if (abs(d) < 0.13) {
		float ends = texture(g_noise, wp.xz * 0.21 + 0.3).r, edge = 0.10, e = abs(d - edge * 0.25);
		float lace = abs(texture(g_noise, wp.xz * 0.55 + TIME * 0.011).g - texture(g_noise, wp.zx * 0.83 - TIME * 0.013).g) * 5.0;
		float shore = smoothstep(edge, edge * 0.2, e) * (1.0 - smoothstep(0.10, 0.10 + 0.9 * max(1.0 - e / edge, 0.001), lace)) * smoothstep(0.25, 0.6, ends);
		// up a wall there is no room for lace: a wet band, and one thin bright line that rocks
		float rock = (textureLod(g_noise, wp.xz * 0.045 + TIME * 0.009, 2.0).g + textureLod(g_noise, wp.zx * 0.08 - TIME * 0.012, 2.0).r - 1.0) * 0.022 + 0.004, px = max(fwidth(d), 0.0005);
		float line = smoothstep(0.004 + px, 0.0, abs(d - rock)) * min(0.008 / px, 1.0) * smoothstep(0.30, 0.65, ends) * 0.30;
		ALBEDO *= 1.0 - 0.42 * smoothstep(0.012, -0.004, d - rock - 0.018) * (1.0 - flat_);
		EMISSION += (g_amb * 0.9 + g_bounce * 0.25) * UV.x * mix(line, shore, flat_);          // no brighter than the evening it's in
	}
	EMISSION *= mix(g_eyes, g_out, smoothstep(0.10, 0.42, UV.x)); FOG = air(wp, eye);
}
