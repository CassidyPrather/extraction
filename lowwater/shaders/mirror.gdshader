shader_type spatial;
// A thing's reflection in still water: each vertex is drawn where the eye sees
// its mirror image on the surface, so it needs no second render and works per eye.
render_mode unshaded, cull_disabled, depth_draw_always;
#include "paint.gdshaderinc"
uniform bool depth_only = false;
uniform bool pools = false;            // reflect in the pools on a street at height `level`, not in the lake
instance uniform float level = 0.0;
varying vec3 wp; varying vec3 wn; varying float cut;
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz;
	float g = pools ? level : g_water;
	cut = wp.y - g;
	float he = max(eye.y - g, 0.01), hp = max(cut, 0.0);
	vec3 m = vec3(wp.x, g - hp, wp.z);
	float t = he / (he + hp);
	float d = length(m - eye);
	vec3 q = mix(eye, m, t * (1.0 - 0.02 / (1.0 + d * 0.02)));
	VERTEX = eye.y < g + 0.05 ? vec3(0.0) : (inverse(MODEL_MATRIX) * vec4(q, 1.0)).xyz;      // nothing to see from below
}
void fragment() {
	if (cut < 0.03) discard;
	float hold = 1.0;
	if (!pools && in_boat((INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz * vec3(1.0, 0.0, 1.0) + vec3(0.0, g_water + 0.02, 0.0))) discard;
	if (pools) {
		vec3 q = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz;
		float low = basin(q.xz, level), fw = min(fwidth(low), 0.05); hold = smoothstep(0.012 + fw, -0.008 - fw, low);
		if (hold < 0.02 || g_water > level) discard;
	}
	if (depth_only) { ALBEDO = vec3(0.0); ALPHA = 0.0; FOG = vec4(0.0); } else {
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz;
	vec3 n = normalize(wn);
	Paint p = paint(wp, n, eye, COLOR, UV, UV2, true);
	vec3 c = p.emit + p.albedo * g_bounce * max(dot(n, g_sun), 0.0) * UV.x * 1.2;
	c = max(c, p.albedo * g_amb * 0.55 * smoothstep(25.0, 90.0, distance(wp, eye)));       // far off, the dark between the leaves is finer than a pixel
	vec3 s = (INV_VIEW_MATRIX * vec4(VERTEX, 1.0)).xyz, v = eye - s; float L = length(v); v /= L;
	vec4 fg = air(wp, eye);
	float f = 0.03 + 0.97 * pow(1.0 - clamp(v.y, 0.0, 1.0), 4.2);
	float shim = texture(g_noise, s.xz * vec2(0.5) + TIME * 0.03).r;
	ALBEDO = mix(c * g_eyes, fg.rgb, fg.a); ALPHA = pools ? clamp(0.10 + 0.88 * pow(1.0 - clamp(v.y, 0.0, 1.0), 3.0), 0.0, 1.0) * hold : clamp(f + 0.05, 0.0, 1.0) * smoothstep(0.2, 0.42, shim + 0.12);
	FOG = vec4(0.0);
	}
}
