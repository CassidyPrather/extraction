// One idea of the sky, used by the sky, the fog, the water and wet stone.
global uniform vec3 g_zen; global uniform vec3 g_mid; global uniform vec3 g_hor; global uniform vec3 g_glow;
global uniform vec3 g_cloud; global uniform vec3 g_sun; global uniform float g_night;
global uniform float g_cloudy;    // more cloud, or less, than on a plain evening
global uniform float g_haze;      // mist lying on the water, 0 to 1
global uniform float g_out;       // and how much brighter what lies outside gets with them: less, or every window would be a white hole
global uniform float g_eyes;      // how far eyes have opened to the dark. Applied here, not after: the picture is kept in ten bits, and the dark would come out in bands
global uniform sampler2D g_noise : repeat_enable, filter_linear_mipmap; global uniform sampler2D g_clouds : repeat_enable, filter_linear_mipmap;

// How much brighter this looks to eyes used to the dark. What is bright already gains less: a window's jamb is not a lamp.
float seen(vec3 e, float outside) {
	float l = dot(e, vec3(0.30, 0.59, 0.11)), g = mix(g_eyes, g_out, outside), y = g * l, over = max(y - 0.42, 0.0);
	return g * max(min(y, 0.42) + over / (1.0 + over * 1.7), min(y, g_out * l)) / max(y, 1e-5);
}
vec3 sky_base(vec3 d) {
	float h = max(d.y, 0.0);
	vec3 c = mix(g_hor, g_mid, smoothstep(0.0, 0.24, h));
	c = mix(c, g_zen, smoothstep(0.14, 0.8, h));
	float a = clamp(dot(normalize(d.xz + 1e-5), normalize(g_sun.xz)) * 0.5 + 0.5, 0.0, 1.0);
	c += g_glow * (pow(a, 4.0) * exp(-h * 4.5) * 0.75 + pow(a, 24.0) * exp(-h * 7.0) * 0.7);
	return c;
}

float ridge(float az, float k, float s) {
	float a = textureLod(g_noise, vec2(az * s, k), 2.0).a, b = textureLod(g_noise, vec2(az * s * 2.0, k + 0.31), 2.0).r;
	return a * 0.62 + b * 0.38;
}

vec3 sky_with(vec3 d, float detail, float with_sun) {
	vec3 c = sky_base(d);
	float a = clamp(dot(normalize(d.xz + 1e-5), normalize(g_sun.xz)) * 0.5 + 0.5, 0.0, 1.0);
	if (d.y > 0.0) {
		// painted clouds (tools/clouds.py): an edge that catches the sun, and a tail that frays away from it
		vec2 q = d.xz / (d.y + 0.16);
		vec2 w = vec2(dot(q, vec2(0.86, 0.5)), dot(q, vec2(-0.5, 0.86))) + vec2(TIME * 0.004, 0.0);          // all of it goes with one wind
		vec2 p = textureLod(g_clouds, w / 7.0 + 0.3, max(log2(0.44 / pow(d.y + 0.16, 1.5)), 0.0) + detail * 2.2).rg;
		float n = p.x + g_cloudy, side = p.y * (1.0 - 0.4 * detail), veil = smoothstep(0.02, 0.14, d.y) * (1.0 - 0.6 * smoothstep(0.5, 0.95, d.y));
		float cov = mix(smoothstep(0.52, 0.80, n), smoothstep(0.585, 0.655, n), side * 0.9) * veil, rim = side * smoothstep(0.60, 0.68, n) * smoothstep(0.90, 0.68, n) * (1.0 - g_night);
		float lit = smoothstep(0.62, 0.98, n);
		vec3 cl = mix(g_cloud, g_glow * 1.05 + g_hor * 0.62, pow(clamp(a, 0.0, 1.0), 1.4) * (1.0 - lit * (0.6 + 1.6 * max(g_cloudy, 0.0))) * (1.0 - smoothstep(0.1, 0.8, d.y) * 0.5));
		cl += (g_glow * 0.42 + g_hor * 0.18) * rim * (0.4 + 0.6 * a);
		cl *= 1.0 - 0.16 * lit * (1.0 - rim);
		c = mix(c, cl, cov * 0.9);
		if (g_night > 0.01) {
			vec3 s = floor(d * 190.0); float r = fract(sin(dot(s, vec3(12.98, 78.23, 37.7))) * 43758.5);
			float ph = fract(dot(s, vec3(0.1031, 0.3713, 0.2297))), tw = 0.7 + 0.3 * sin(TIME * (0.6 + 2.4 * ph) + ph * 90.0);          // each in its own time: r is much the same for all that are stars
			float dotp = smoothstep(0.42, 0.1, length(fract(d * 190.0) - 0.5));
			c += vec3(0.8, 0.88, 1.0) * step(0.9965, r) * dotp * tw * g_night * (1.0 - cov) * smoothstep(0.08, 0.3, d.y) * 1.4;
		}
	}
	float disc = dot(d, g_sun);
	float near = max(disc, 0.0);           // the air round the sun shines too, most of all close in
	c += g_glow * ((pow(near, 1800.0) * 1.1 + pow(near, 260.0) * 0.42) * with_sun * (1.0 - g_haze * 0.7) + pow(near, 36.0) * (0.16 + 0.3 * g_haze)) * smoothstep(-0.02, 0.03, g_sun.y);
	c += g_glow * smoothstep(0.99991, 0.99996, disc) * mix(9.0, 2.0, g_haze) * step(0.0, d.y + 0.05) * with_sun;
	// three ridges of hills, each paler than the one in front
	float az = atan(d.z, d.x) / 6.2831853;
	for (int i = 0; i < 3; i++) {
		float fi = float(i);
		float top = (0.155 - fi * 0.043) * (0.35 + 1.15 * ridge(az, 0.17 + fi * 0.29, 1.0 + fi)) - 0.012;
		top *= mix(1.0, 0.12, smoothstep(0.90, 0.995, a));          // the lake runs out between them where the sun goes down
		float el = d.y / length(d.xz);
		float edge = 0.0016 + 0.022 * detail, m = smoothstep(top + edge, top - edge, el);          // ripples blur an outline
		vec3 hc = mix(g_cloud * vec3(0.62, 0.72, 0.95), sky_base(vec3(d.x, max(d.y, 0.02), d.z)), 0.62 - fi * 0.2);
		hc = mix(hc, sky_base(vec3(d.x, max(d.y, 0.0), d.z)), 0.55 * smoothstep(top, 0.0, el));      // haze in the valleys
		c = mix(c, hc, m);
	}
	c = mix(c, sky_base(normalize(vec3(d.x, max(d.y, 0.03), d.z))), 1.0 - exp(-g_haze * 0.36 / max(d.y, 0.02)));          // the same mist as between here and the hills
	return c;
}
vec3 sky_color(vec3 d, float detail) { return sky_with(d, detail, 1.0); }
