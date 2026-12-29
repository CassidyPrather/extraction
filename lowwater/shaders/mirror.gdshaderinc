// A thing's reflection in still water, without a second render, and right for each
// eye: draw the thing itself upside down below the surface, but give it the depth of
// the surface where the eye sees it. Both are flat across a flat face, so the
// whole can be worked out at the corners and nothing bends or fights.
#include "paint.gdshaderinc"
uniform bool depth_only = false;
uniform bool pools = false;            // reflect in the pools on a street at height `level`, not in the lake
instance uniform float level = 0.0;
instance uniform float there = 1.0;     // fades in and out with the water
instance uniform float flooded = 0.0;      // 1: a flooded room in its own floor of water
instance uniform float front = 1.0;     // more: as if it stood that much nearer, to win from what it is set in. A slice this thin can't tell a window from its wall
global uniform vec3 g_sunlight;
// How thick a slice of depth reflections get. The same for all, or the far would cover the near; more, and they creep over what stands in the water: by this much of the way to you, so a pool, with things standing all about in it, gets less
const float room = 0.05, room_pool = 0.010;
varying vec3 wp; varying vec3 wn; varying float cut;
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz;
	float g = pools ? level : g_water;
	cut = wp.y - g;
	float he = max(eye.y - g, 0.01);
	vec3 m = vec3(wp.x, g - cut, wp.z);
	vec4 d = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(m - eye, 0.0)), e = PROJECTION_MATRIX * (VIEW_MATRIX * vec4(eye, 1.0));
	POSITION = eye.y < g + 0.05 ? vec4(2.0, 2.0, 2.0, 1.0) : d + e * ((he + cut) / he * (pools ? 1.0015 : 1.003) + (pools ? room_pool : room) * front);      // nothing to see from below
}
void fragment() {
	float hold = 1.0;
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz;
	if (cut < 0.002 - min(fwidth(cut), 0.4)) discard;          // a wall meets itself, to the pixel, or a line of sky shows at its foot
	float g = pools ? level : g_water, he = max(eye.y - g, 0.01);
	vec3 s = eye + (vec3(wp.x, g - cut, wp.z) - eye) * he / (he + cut);                 // where on the water you see it
	if (!pools && in_boat(s * vec3(1.0, 0.0, 1.0) + vec3(0.0, g_water + 0.02, 0.0))) discard;
	if (pools) {
		vec2 street = level > -12.0 ? vec2(-59.0, -36.5) : level > -20.0 ? vec2(-22.9, 16.6) : level > -24.0 ? vec2(16.6, 35.6) : vec2(35.6, 51.0);          // a street's water stops where the street does, or it would hang in the air over the one below
		if (s.x < -36.0 || s.x > 47.0 || s.z < street.x || s.z > street.y) discard;
		float low = basin(eye.xz + (s.xz - eye.xz) * (he + 0.047) / he, level), fw = min(fwidth(low), 0.05); hold = smoothstep(0.004 + fw, -0.004 - fw, low) * smoothstep(0.0, -0.12, g_water - level);          // the lake has to have left before what it leaves can shine
		if (hold < 0.02 || g_water > level) discard;
	}
	if (depth_only) { ALBEDO = vec3(0.0); ALPHA = 0.0; FOG = vec4(0.0); } else {
	vec3 n = normalize(wn);
	vec2 lit = vec2(max(UV.x, 0.62 * smoothstep(80.0, 180.0, distance(wp, eye))), UV.y);
	Paint p = paint(wp, n, eye, COLOR, lit, UV2, true);
	vec3 c = p.emit + p.albedo * g_sunlight * max(dot(n, g_sun), 0.0) * lit.x;
	c = max(c, p.albedo * g_amb * 0.55 * smoothstep(25.0, 90.0, distance(wp, eye)));       // far off, the dark between the leaves is finer than a pixel
	vec3 v = eye - s; float L = length(v); v /= L;
	vec4 fg = air(wp, eye);
	float f = 0.03 + 0.97 * pow(1.0 - clamp(v.y, 0.0, 1.0), 4.2);
	float shim = texture(g_noise, s.xz * vec2(0.5) + TIME * 0.03).r;
	ALBEDO = mix(c * (flooded > 0.5 ? seen(c, smoothstep(0.10, 0.42, lit.x)) : g_out), fg.rgb, fg.a) * (pools ? 0.80 : 1.0); ALPHA = pools ? clamp(0.10 + 0.88 * pow(1.0 - clamp(v.y, 0.0, 1.0), 3.0), 0.0, 1.0) * hold : clamp(f + 0.05, 0.0, 1.0);
	float whole = there;
	ALPHA = mix(ALPHA, hold, smoothstep(0.90, 0.99, dot(reflect(-v, vec3(0.0, 1.0, 0.0)), g_sun)));          // what stands before the sun hides it here too
	if (pools) ALPHA *= whole;
	else {          // the lake itself isn't drawn where this is, or its sky would shine through the houses. So between the ripples, the sky is put in here
		whole *= max(smoothstep(0.2, 0.42, shim + 0.12), flooded);
		vec4 w = lake_face(s, v, L); float lost = min(g_haze * 1.5, 1.0) * fg.a;          // and what the mist hides turns into the water round it, not into something paler
		ALBEDO += (w.rgb - fg.rgb) * lost; ALPHA = mix(ALPHA, w.a, lost);
		if (whole < 0.999) { float both = mix(w.a, ALPHA, whole); ALBEDO = mix(w.rgb * w.a, ALBEDO * ALPHA, whole) / max(both, 0.001); ALPHA = both; }
	}
	FOG = vec4(0.0);
	}
}
