shader_type spatial;
render_mode ambient_light_disabled, specular_schlick_ggx, cull_back;
#include "paint.gdshaderinc"
uniform bool lake = true;
instance uniform vec4 glow_add : source_color = vec4(0.0);
varying vec3 wp; varying vec3 wn;
varying vec3 tilt; varying float gloss;          // how much more the ground faces a low sun than it should
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz;
	wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	// UV2.y: how far along a weed this is, in metres. Under water weed stands up
	// and sways; the lake leaves it lying. Negative means it hangs from above.
	if (abs(UV2.y) > 0.001 && UV2.x > 0.5 && abs(UV2.x - 10.0) > 0.5 && abs(UV2.x - 3.0) > 0.46 && abs(UV2.x - 9.3) > 0.1 && abs(UV2.x - 13.5) > 1.96) {
		float q = abs(UV2.y), under = smoothstep(0.1, -0.7, wp.y - g_water);
		float t = TIME * mix(1.4, 0.7, under) + wp.x * 0.7 + wp.z * 0.5;
		vec3 s = vec3(sin(t), 0.0, cos(t * 0.83)) * q * mix(0.03, 0.22, under);
		if (UV2.x < 6.5) {
			vec2 way = normalize(wn.xz + 1e-4); float edge = fract(UV2.y * 256.0 + 0.25) > 0.5 ? 1.0 : 0.0; if (UV2.y > 0.0) way = edge > 0.5 ? vec2(way.x * 0.504 + way.y * 0.864, way.y * 0.504 - way.x * 0.864) : vec2(way.x * 0.659 - way.y * 0.753, way.y * 0.659 + way.x * 0.753);          // a blade's two edges face apart; the way it lies is between them
			if (UV2.y > 0.0) { s.y += q * 0.80 * under; s.xz -= way * q * 0.62 * under; }          // it is built lying down
			else s.y += q * 1.7 * under;
			if (s.y > 0.0) {                                 // up to the top of the water, and along it from there
				float over = s.y - clamp(g_water - 0.02 - wp.y, 0.0, s.y); s.y -= over;
				s.xz += normalize(way + vec2(sin(wp.z * 2.0), cos(wp.x * 2.0)) * 0.5 + 1e-4) * over * 0.7;
			}
		}
		VERTEX += (inverse(MODEL_MATRIX) * vec4(s, 0.0)).xyz; wp += s;
	}
}
void fragment() {
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz;
	vec3 n = normalize(wn);
	vec2 q = (wp.xz - g_boat.xz) / vec2(1.3, 3.2);              // the ferry keeps the sky off what it stands on
	float under = smoothstep(1.4, 0.3, length(q)) * smoothstep(1.3, 0.0, abs(g_boat.y - wp.y)) * 0.85;
	Paint p = paint(wp, n, eye, COLOR, vec2(max(UV.x, 0.62 * smoothstep(80.0, 180.0, distance(wp, eye))), UV.y) * (1.0 - under) * touch(wp, n), UV2, lake);          // far off the light is kept too far apart to trust
	if (abs(UV2.x - 6.0) > 0.5) p.normal = normalize(p.normal + g_sun * min(max(dot(n, g_sun), 0.0) * 2.2 + 0.03 - dot(p.normal, g_sun), 0.0));          // a bump stands in the shade of its neighbours when the sun only grazes what it's on
	float low = smoothstep(0.86, 0.97, n.y) * smoothstep(0.0, 0.05, g_sun.y) * smoothstep(0.12, 0.45, UV.x); p.emit *= 1.0 - 0.16 * low;
	tilt = (VIEW_MATRIX * vec4((p.normal - n) * 1.5 + vec3(g_sun.x, 0.0, g_sun.z) * 0.75 * smoothstep(0.08, 0.35, p.rough) * (1.0 - 0.35 * p.wet), 0.0)).xyz * low;
	vec3 lp = normalize(g_flame.xyz - wp); if (g_flame.w > 0.5) p.normal = normalize(p.normal + lp * min(max(dot(n, lp), 0.0) * 2.2 - dot(p.normal, lp), 0.0));          // nor does it catch a lantern that's round the corner
	ALBEDO = p.albedo; ROUGHNESS = settle(p.rough, p.normal); SPECULAR = wp.y < g_water ? 0.0 : mix(0.25, mix(0.19, 0.5, smoothstep(0.3, 0.8, abs(n.y))), p.wet);
	if (abs(UV2.x - 6.0) < 0.5) SPECULAR *= 0.25;                        // leaves are dull
	if (abs(UV2.x - 5.0) < 0.5) SPECULAR *= smoothstep(0.93, 0.985, n.y);               // a mud bank isn't a mirror, however low the sun
	if (abs(UV2.x - 7.0) > 0.5 && abs(UV2.x - 9.0) > 0.5) SPECULAR *= mix(smoothstep(0.04, 0.45, abs(dot(n, normalize(eye - wp)))), 1.0, smoothstep(0.85, 0.97, abs(n.y)));          // seen edge-on into the sun, a damp wall would flare white
	NORMAL = normalize((VIEW_MATRIX * vec4(facing(p.normal, normalize(eye - wp)), 0.0)).xyz);
	EMISSION = p.emit + glow_add.rgb * glow_add.a;
	float bed = length(fwidth(wp.xz)); if (wp.y < g_water) ALBEDO *= 1.0 + caustic(wp, bed) * 2.2 * exp((wp.y - g_water) * 0.12) * smoothstep(0.1, 0.6, n.y + 0.3);          // the ripples only gather what sun gets here
	float flat_ = smoothstep(0.1, 0.8, abs(n.y)), d = wp.y - g_water;          // where the lake laps
	if (d > -0.05 && (d < 0.8 || abs(wp.y) < 1.4) && flat_ < 0.9 && UV2.x < 14.6 && abs(UV2.x - 6.0) > 0.5 && !in_boat(wp) && !(max(abs(wp.x + 9.6), abs(wp.z + 17.2)) < 2.25 && wp.y > 0.0)) {            // (not on the walls inside the belfry) wet to where the ripples reach; and where the lake stands most of the day, slime, and a pale line above that
		vec2 q = vec2(wp.x + wp.z, wp.y); float rag = (texture(g_noise, q * vec2(0.9, 0.22)).g - 0.5) * 0.22 + (texture(g_noise, q * vec2(3.1, 0.7)).r - 0.5) * 0.07, px = fwidth(d) + 0.004, w = 1.0 - flat_;
		float soak = smoothstep(0.26 + px, 0.10 - px, d + rag) * w, slime = smoothstep(0.11 + px, 0.11 - px, wp.y + rag) * smoothstep(-1.3, -0.5, wp.y) * w, salt = smoothstep(0.018 + px, 0.018 - px, abs(wp.y - 0.17 + rag * 0.25)) * w * smoothstep(0.35, 0.55, texture(g_noise, q * 0.31).b);
		vec3 m = mix(vec3(1.0), vec3(0.40, 0.47, 0.36), slime) * (1.0 + 0.35 * salt); ALBEDO *= m; EMISSION *= m; m = mix(vec3(1.0), vec3(0.62), soak * (1.0 - slime)); ALBEDO *= m; EMISSION *= m; ROUGHNESS = mix(ROUGHNESS, 0.35, max(slime, soak));
	}
	if (abs(d) < 0.13) {
		float ends = texture(g_noise, wp.xz * 0.21 + 0.3).r, edge = 0.10, e = abs(d - edge * 0.25);
		float lace = abs(texture(g_noise, wp.xz * 0.55 + TIME * 0.011).g - texture(g_noise, wp.zx * 0.83 - TIME * 0.013).g) * 5.0;
		float fine = smoothstep(0.7, 0.15, fwidth(wp.x) + fwidth(wp.z));          // along the shore the holes in it are too small to see, and it is a white line no longer
		float shore = smoothstep(edge, edge * 0.2, e) * mix(0.22, 1.0 - smoothstep(0.10, 0.10 + 0.9 * max(1.0 - e / edge, 0.001), lace), fine) * smoothstep(0.25, 0.6, ends);
		// up a wall there is no room for lace: a wet band, and one thin bright line that rocks
		float rock = (textureLod(g_noise, wp.xz * 0.045 + TIME * 0.009, 2.0).g + textureLod(g_noise, wp.zx * 0.08 - TIME * 0.012, 2.0).r - 1.0) * 0.022 + 0.004, px = max(fwidth(d), 0.0005);
		float line = smoothstep(0.004 + px, 0.0, abs(d - rock)) * min(0.008 / px, 1.0) * smoothstep(0.30, 0.65, ends) * 0.30;
		ALBEDO *= 1.0 - 0.42 * smoothstep(0.012, -0.004, d - rock - 0.018) * (1.0 - flat_);
		EMISSION += (g_amb * 0.9 + g_bounce * 0.25) * UV.x * mix(line, shore * 0.55 * smoothstep(130.0, 25.0, distance(wp, eye)), smoothstep(0.72, 0.90, abs(n.y)));          // no brighter than the evening it's in
	}
	EMISSION *= seen(EMISSION, smoothstep(0.10, 0.42, UV.x)); FOG = air(indoors(wp, eye, UV.x), eye); gloss = SPECULAR;
}

// As the engine's own light, line for line, but for one thing: to the sun, and only to the sun, the ground leans a little. A low sun finds something
// facing it in any trodden ground, and without that all floors are in shade from five o'clock on. To a lamp a floor stays a floor.
float fifth(float u) { float m = 1.0 - u, q = m * m; return q * q * m; }
void light() {
	vec3 n = LIGHT_IS_DIRECTIONAL ? normalize(NORMAL + tilt) : NORMAL, h = normalize(VIEW + LIGHT);
	float nl = min(dot(n, LIGHT), 1.0), l = max(nl, 0.0), v = max(abs(dot(n, VIEW)), 1e-4), nh = clamp(dot(NORMAL, h), 0.0, 1.0), lh = clamp(dot(LIGHT, h), 0.0, 1.0);
	DIFFUSE_LIGHT += LIGHT_COLOR * ATTENUATION * l / PI;
	float a = ROUGHNESS * ROUGHNESS, d = nh * a, k = a / max(1.0 - nh * nh + d * d, 1e-5), sl = max(dot(NORMAL, LIGHT), 0.0), f0 = 0.16 * gloss * gloss;
	SPECULAR_LIGHT += LIGHT_COLOR * ATTENUATION * SPECULAR_AMOUNT * sl * (k * k / PI) * (0.5 / mix(2.0 * sl * v, sl + v, a)) * (f0 + (clamp(f0 * 50.0, 0.0, 1.0) - f0) * fifth(lh));
}
