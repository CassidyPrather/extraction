// Vertex-painted surfaces: baked sky light, sun bounce and lamplight, plus what
// the lake has done to them. Included by paint, mirror and held.
#include "sky.gdshaderinc"
global uniform vec3 g_amb; global uniform vec3 g_bounce; global uniform vec3 g_deep;
global uniform float g_lamp; global uniform float g_water; global uniform float g_wet; global uniform float g_mist;
global uniform sampler2D g_cobble : repeat_enable, filter_linear_mipmap_anisotropic;
global uniform sampler2D g_sett : repeat_enable, filter_linear_mipmap_anisotropic;
global uniform sampler2D g_grit : repeat_enable, filter_linear_mipmap_anisotropic;
global uniform sampler2D g_drift : repeat_enable, filter_linear_mipmap_anisotropic;
global uniform sampler2D g_turf : repeat_enable, filter_linear_mipmap_anisotropic;
global uniform sampler2D g_mud : repeat_enable, filter_linear_mipmap_anisotropic;
global uniform sampler2D g_touch : repeat_disable, filter_linear_mipmap;
global uniform sampler2D g_leaf : repeat_enable, filter_linear_mipmap_anisotropic;
global uniform sampler2D g_ashlar : repeat_enable, filter_linear_mipmap_anisotropic;

global uniform vec4 g_boat;
global uniform vec4 g_flame;                              // your lantern, and whether it burns: then 1, and as much again as it is bright

// Inside the ferry's hull: the lake stays out of it. Same curve as hull() in tools/town.py.
bool in_boat(vec3 p) {
	vec3 q = p - g_boat.xyz; float s = abs(q.z) / 2.9;
	if (s > 0.985 || q.y < 0.03 || q.y > 1.2) return false;
	return abs(q.x) < 1.075 * pow(1.0 - pow(s, 2.4) * (q.z > 0.0 ? 1.0 : 0.55), 0.75) * 0.955;
}

// Fields and their edges on the hills above the lake.
vec3 fields(vec3 c, vec2 p, float soft) {
	vec2 q = vec2(p.x * 0.93 + p.y * 0.37, p.y * 0.93 - p.x * 0.37) / vec2(44.0, 30.0); q.y -= 6.0;
	float row = floor(q.y); q.x += fract(row * 0.618); vec2 f = fract(q); float id = fract(floor(q.x) * 0.381 + row * 0.729);
	vec3 t = id < 0.3 ? vec3(0.80, 0.95, 0.62) : id < 0.55 ? vec3(1.32, 1.08, 0.66) : id < 0.75 ? vec3(1.05, 1.08, 0.82) : id < 0.9 ? vec3(0.72, 0.80, 0.60) : vec3(1.18, 0.86, 0.62);
	if (p.y < 0.0) t = mix(t, vec3(0.86, 0.84, 0.66), 0.80);                    // nobody ploughs our side
	float furrow = p.y > 0.0 && id > 0.3 && id < 0.9 ? sin(f.y * 190.0) * 0.07 * (1.0 - soft) : 0.0;
	float e = min(min(f.x, 1.0 - f.x) * 44.0, min(f.y, 1.0 - f.y) * 30.0);
	return c * mix(vec3(0.62, 0.66, 0.5), t * (1.0 + furrow), smoothstep(0.6, 2.6, e));
}

vec4 tri(sampler2D t, vec3 p, vec3 n) {
	vec3 w = pow(abs(n), vec3(4.0)); w /= w.x + w.y + w.z;
	return texture(t, p.zy) * w.x + texture(t, p.xz) * w.y + texture(t, p.xy) * w.z;
}

// One long stone of a row, laid end to end: slope along and across, height, tone.
vec4 flag(vec2 q, vec2 size, vec2 fw) {
	float row = floor(q.y / size.y), wide = size.x * (0.86 + 0.28 * fract(row * 0.618 + 0.2)); q.x += fract(row * 0.37) * wide; vec2 c = vec2(floor(q.x / wide), row);
	vec2 h = fract(sin(vec2(dot(c, vec2(12.99, 78.23)), dot(c, vec2(39.35, 11.14)))) * 43758.5), a = fract(q / vec2(wide, size.y)) * vec2(wide, size.y), b = vec2(wide, size.y) - a;
	vec2 e = min(a, b) - 0.007, r = max(0.030 - e, 0.0) / 0.030; float k = clamp(1.0 - 0.030 / max(max(fw.x, fw.y), 1e-5) * 0.0 - length(r), 0.0, 1.0);
	return vec4(sign(a - b) * r * 0.42 * step(length(r), 1.2) * smoothstep(0.05, 0.01, max(fw.x, fw.y)) + (h - 0.5) * 0.05, 0.86 * smoothstep(0.0, 0.55 + 30.0 * max(fw.x, fw.y), k + 15.0 * max(fw.x, fw.y)), h.x);
}

// How the town is paved: the square cobbled by hand, the streets in courses of setts, a gutter down the middle of each and a row of worn flags
// for either wheel. Slope along x and z, height (0 in a joint), tone. `run`: 1 on the flags, -1 in the gutter.
vec4 paving(vec2 p, out float run) {
	bool lane = p.x < -36.0, square = !lane && p.y > -36.6 && p.y < 16.2; vec2 dx = dFdx(p), dy = dFdy(p), fw = abs(dx) + abs(dy);
	vec2 q = lane ? vec2(p.y, p.x + 41.0) : vec2(p.x, p.y - (p.y < -36.6 ? -41.5 : square ? 12.2 : p.y < 32.0 ? 21.4 : 43.0)); float a = abs(q.y); run = 0.0;
	vec4 round_ = texture(g_cobble, p * 0.275, 0.95), sett = lane ? textureGrad(g_sett, p / 2.56, dx * 0.7, dy * 0.7) : textureGrad(g_sett, p.yx / 2.56, dx.yx * 0.7, dy.yx * 0.7);
	round_.rg -= 0.5; sett.rg = lane ? sett.rg - 0.5 : sett.gr - 0.5;
	vec4 o = square ? round_ : sett; if (p.y < -23.0 && square && !lane) o = sett;
	if (square && p.y < 10.6) {                      // eight rows of flags run out from the round where the ferry comes down
		vec2 r = p - vec2(2.0, 1.0); float l = length(r), an = floor(atan(r.y, r.x) / 0.785398 + 0.5) * 0.785398; vec2 u = vec2(cos(an), sin(an)), w = vec2(dot(r, u), dot(r, vec2(-u.y, u.x)));
		if (l < 9.7 || abs(w.y) > 0.30 || p.y < -22.0) return o;
		vec4 s = flag(w + vec2(0.0, 0.30), vec2(0.95, 0.60), fw); run = 1.0; s.xy = u * s.x + vec2(-u.y, u.x) * s.y; return s;
	}
	float g = 0.19; vec4 s = a < g ? flag(q + vec2(0.0, g), vec2(0.42, g), lane ? fw.yx : fw) : flag(vec2(q.x + 0.3, abs(q.y) - 0.80 + (q.y > 0.0 ? 9.6 : 4.8)), vec2(1.15, 0.48), lane ? fw.yx : fw);
	if (lane) { s.xy = s.yx; if (a >= g && q.y < 0.0) s.x = -s.x; } else if (a >= g && q.y < 0.0) s.y = -s.y;
	if (a < g) { run = -1.0; s.z *= 0.72; return s; }
	if (a > 0.80 && a < 1.28) { run = 1.0; return s; }
	return o;
}

// One where the pools have the town in them: on a street, as in mirror.gdshader.
float street(vec3 p) {
	float ends = smoothstep(-36.0, -33.5, p.x) * smoothstep(47.0, 44.5, p.x); if (ends <= 0.0) return 0.0;          // it gives way to the plain wet ground beyond, not at a stroke
	vec3 s = p.z < -36.5 ? vec3(-59.0, -36.5, -10.5) : p.z < 16.6 ? vec3(-22.9, 16.6, -17.5) : p.z < 35.6 ? vec3(16.6, 35.6, -21.5) : vec3(35.6, 51.0, -25.0);
	return p.z > s.x && p.z < s.y && abs(p.y - s.z) < 0.3 ? ends : 0.0;
}

// Below zero where a pool stands. Some are placed, the rest lie where the noise is low,
// and all of them shrink for a while after the lake has gone.
float basin(vec2 p, float y) {
	const vec4 dry[10] = vec4[](vec4(36.5, -3.6, 4.2, 4.8), vec4(-20.6, -52.0, 4.8, 4.2), vec4(-18.8, 31.2, 4.8, 3.7), vec4(2.4, 31.2, 5.1, 3.7), vec4(31.0, 43.4, 4.2, 4.8), vec4(1.2, -17.6, 8.0, 4.7), vec4(-9.6, -17.2, 2.8, 2.8),
		vec4(14.2, -16.8, 2.4, 6.9), vec4(14.2, 19.9, 2.4, 4.2), vec4(14.2, 38.5, 2.4, 3.8));      // no pools indoors, nor over the stairs
	float shore = 0.0; for (int i = 0; i < 10; i++) { vec2 d = abs(p - dry[i].xy) - dry[i].zw; float o = max(d.x, d.y); if (o < 0.0) return 1.0; shore = max(shore, smoothstep(0.7, 0.0, o)); }          // and towards them they give out, or one would end in a ruled line
	float low = texture(g_noise, p * 0.021 + 0.31).r * 0.74 + texture(g_noise, p * 0.13).g * 0.18 + texture(g_noise, p * 0.7).g * 0.03;
	const vec3 at[7] = vec3[](vec3(1.0, -7.5, 5.0), vec3(8.5, 6.0, 3.6), vec3(-13.0, -3.0, 3.4), vec3(-14.0, 22.5, 3.2), vec3(4.0, 23.5, 3.6), vec3(-12.0, 41.5, 4.5), vec3(-41.0, -40.0, 2.6));
	for (int i = 0; i < 7; i++) { vec2 d = (p - at[i].xy) / at[i].z; low -= 0.24 * exp(-dot(d, d)); }
	low += 0.16 * shore; float run; low += (paving(p, run).z - 0.62) * 0.060 - 0.045 * step(run, -0.5);             // water finds the joints first, and the gutter
	return low - mix(0.33, 0.25, smoothstep(0.0, 9.0, y - g_wet));
}

// What the lake left: rippled mud with a pebble or a shell in it.
vec3 silt(vec3 c, vec3 wp, vec4 broad, vec4 fine, vec3 n, out vec3 nn) {
	vec2 p = n.y > 0.72 ? wp.xz : abs(n.x) > abs(n.z) ? wp.zy : wp.xy;          // a steep bank is painted from the side, or it would run in streaks
	vec4 a = texture(g_noise, p * 2.1 + broad.rg * 0.4), b = texture(g_noise, p * vec2(6.3, 7.7)), pb = texture(g_cobble, p * 1.15 + 0.37);
	float rip = texture(g_noise, vec2(p.x * 0.35 + p.y * 0.12, p.y * 1.5 - p.x * 0.5)).g;
	float peb = smoothstep(0.62, 0.85, n.y) * step(0.90, pb.a) * smoothstep(0.35, 0.6, pb.b) * smoothstep(0.42, 0.62, broad.g * 0.6 + fine.b * 0.4);
	float lawn = smoothstep(0.5, 1.6, wp.y + broad.g); peb *= 1.0 - lawn;                   // above the lake: turf
	vec4 t1 = texture(g_noise, p * vec2(9.0, 2.6) + a.rg * 0.5), t2 = texture(g_noise, vec2(p.x + p.y, p.y - p.x) * vec2(2.2, 7.6) + a.gb * 0.5);
	nn = normalize(n + vec3(a.r - 0.5 + (b.r - 0.5) * 0.7, 0.0, a.g - 0.5 + (rip - 0.5) * 0.9) * 0.55 + vec3(pb.r - 0.5, 0.0, pb.g - 0.5) * peb);
	// under the lake: mud in two tones and beds of weed, each with an edge, as in the streets. Above it: turf, bracken, bleached grass
	vec4 far = texture(g_noise, p * 0.041 + 0.3), mid = texture(g_noise, p * 0.17 + 0.2); float px = fwidth(p.x) + fwidth(p.y), e = 0.012 + min(px * 0.04, 0.10);
	vec3 bed = mix(vec3(0.300, 0.250, 0.175), vec3(0.385, 0.325, 0.230), smoothstep(0.49 - e, 0.49 + e, far.g * 0.70 + mid.r * 0.24 + fine.b * 0.06)) * (0.94 + 0.22 * (rip - 0.5) + 0.16 * (a.b - 0.5));
	float grown = smoothstep(0.535 - e * 2.0, 0.575 + e * 2.0, far.a * 0.44 + far.r * 0.20 + mid.r * 0.18 + a.g * 0.10 + b.r * 0.08 + (0.9 - n.y) * 0.4); vec3 green = mix(vec3(0.150, 0.165, 0.075), vec3(0.215, 0.220, 0.100), smoothstep(0.50 - e, 0.50 + e, mid.r)) * (0.90 + 0.30 * (b.g - 0.5));
	if (wp.x > 43.0 && wp.x < 210.0 && n.y > 0.72) {          // two streets of the town went on as cart tracks: ruts, and what grew between them
		float wind = (sin(wp.x * 0.061) * 5.0 + sin(wp.x * 0.027 + 1.0) * 9.0) * smoothstep(44.0, 120.0, wp.x), off = min(abs(wp.z - 22.5 - wind), abs(wp.z + 41.0 + wind * 0.7)) + (fine.g - 0.5) * 0.5, there = smoothstep(210.0, 120.0, wp.x) * smoothstep(0.25, 0.45, mid.r);
		grown *= 1.0 - there * smoothstep(2.1, 1.7, off); grown = max(grown, there * smoothstep(0.42 + e * 8.0, 0.42 - e * 8.0, off)); bed = mix(bed, vec3(0.47, 0.41, 0.31), there * smoothstep(0.42 + e * 9.0, 0.42 - e * 9.0, abs(off - 0.95)) * 0.8);
	}
	if (wp.z > 78.0 && wp.z < 215.0 && abs(wp.x + 41.0) < 4.0 && n.y > 0.72) {          // and the road over the bridge, up through the fields to the villages
		float off = abs(wp.x + 41.0) + (fine.g - 0.5) * 0.5, there = smoothstep(78.0, 82.0, wp.z) * smoothstep(0.20, 0.38, mid.r);
		grown *= 1.0 - there * smoothstep(2.1, 1.7, off); grown = max(grown, there * smoothstep(0.42 + e * 8.0, 0.42 - e * 8.0, off)); bed = mix(bed, vec3(0.47, 0.41, 0.31), there * smoothstep(0.42 + e * 9.0, 0.42 - e * 9.0, abs(off - 0.95)) * 0.8);
	}
	if (n.y > 0.72) {                                             // where it has dried it has cracked, as in the streets
		vec4 md = texture(g_mud, p / 2.4), wide = texture(g_mud, p / 7.3 + 0.4); float dry = smoothstep(0.42, 0.56, mid.a * 0.6 + broad.r * 0.4) * smoothstep(0.6, 0.0, grown) * (1.0 - lawn) * smoothstep(0.02, 0.30, wp.y - g_water), k = smoothstep(0.10, 0.03, px); vec2 g = mix(wide.rg, md.rg, k) - 0.5;
		bed = mix(bed, bed * vec3(1.22, 1.24, 1.26) * (1.0 + (mix(wide.a, md.a, k) - 0.5) * 0.5) * (1.0 - 0.65 * (1.0 - mix(wide.b, md.b, k))), dry); nn = normalize(nn + vec3(g.x, 0.0, g.y) * 1.3 * dry);
	}
	bed *= mix(vec3(1.0), vec3(0.62, 0.64, 0.66), smoothstep(-17.0, -28.0, wp.y));          // the lower, the longer under, and the wetter still
	bed = mix(bed, green, grown); nn = normalize(nn + vec3(a.b - 0.5, 0.0, b.b - 0.5) * 0.5 * grown);
	float t0 = smoothstep(0.53 - e, 0.53 + e, far.g * 0.6 + mid.b * 0.28 + a.r * 0.12), t2_ = smoothstep(0.62 - e, 0.62 + e, far.r * 0.64 + mid.g * 0.24 + a.g * 0.12);
	vec3 turf = c * mix(mix(vec3(0.96, 0.94, 0.80), vec3(0.72, 0.77, 0.66), t0), vec3(1.18, 0.86, 0.56), t2_) * (0.86 + 0.28 * broad.r);
	// near to, it is blades: two lays of them at different turns, so the eye finds no repeat. The brown ones are last year's
	vec4 g1 = texture(g_turf, p / 1.75), g2 = texture(g_turf, vec2(p.x * 0.80 + p.y * 0.60, p.y * 0.80 - p.x * 0.60) / 2.3 + 0.37); float two = smoothstep(0.46, 0.54, a.a * 0.5 + mid.r * 0.5); vec4 tf = mix(g1, g2, two);
	float near_ = smoothstep(0.030, 0.006, px); vec3 blade = mix(vec3(1.0), mix(vec3(0.86, 1.02, 0.80), vec3(1.42, 1.14, 0.78), smoothstep(0.70, 0.95, tf.a)), near_);
	turf *= mix(0.70 + 1.1 * (max(t1.b, t2.b) - 0.35), 0.34 + 1.30 * tf.b, max(near_, 0.35)) * blade; nn = normalize(nn + mix(vec3(t1.r - 0.5, 0.0, t2.r - 0.5) * 0.5, vec3(tf.r - 0.5, 0.0, tf.g - 0.5) * 1.1, near_) * lawn);
	float beach = exp(-(wp.y - 0.1) * (wp.y - 0.1) * 1.6); c = mix(mix(bed, c * (0.80 + 0.40 * fine.b), 0.75 * beach), turf, lawn);
	return mix(c, mix(vec3(0.30, 0.27, 0.23), vec3(0.62, 0.56, 0.46), fract(pb.a * 13.0)), peb * 0.75);
}

// Timber: q = metres along and across the grain. Returns a tint, how open the grain is there, and a crack.
vec2 cut_end(vec2 q) {                              // a sawn end shows the rings of the tree it came from, round a heart that is hardly ever in the board
	if (q.x < 900.0) return q;
	float id = floor((q.x - 1000.0) * 0.5); vec2 l = vec2(q.x - 1001.0 - id * 2.0, q.y) - (id < 200.0 ? vec2((fract(id * 0.618) - 0.5) * 0.14, 0.02 + 0.10 * fract(id * 0.382)) : vec2(0.004, -0.003));
	return vec2(atan(l.x, -l.y) * 0.03 + id * 0.37, length(l) * (id < 200.0 ? 1.6 : 3.6));
}
vec3 grain(vec2 q, float px) {
	vec4 slow = texture(g_noise, vec2(q.x * 0.13, q.y * 0.9)), mid = texture(g_noise, vec2(q.x * 0.55, q.y * 5.0 + slow.r * 0.4)), fib = texture(g_noise, vec2(q.x * 1.7, q.y * 23.0));
	float ring = q.y * 21.0 + slow.r * 8.5 + slow.g * 2.0;                              // growth rings, cut lengthways
	float r = abs(fract(ring) * 2.0 - 1.0); r = mix(0.5, smoothstep(0.0, 0.85, r), smoothstep(0.7, 0.2, fwidth(ring)));
	vec2 kc = vec2(q.x * 1.1, q.y * 4.6), ki = floor(kc); float kh = fract(sin(dot(ki, vec2(12.9898, 78.233))) * 43758.5);
	float kd = length((fract(kc) - vec2(0.3 + 0.4 * fract(kh * 17.0), 0.5)) * vec2(0.9, 0.22) * 9.0);
	float knot = kh > 0.90 ? smoothstep(0.42, 0.10, kd) : 0.0;
	float crack = smoothstep(0.70, 0.80, mid.b * 0.75 + fib.r * 0.25) * smoothstep(0.012, 0.002, px);
	return vec3((0.74 + 0.30 * r + 0.34 * (fib.g - 0.5) + 0.34 * (mid.g - 0.5) + 0.22 * (slow.b - 0.5)) * (1.0 - 0.55 * knot), r, crack);
}

// At the rim of a thin triangle the smoothed normal can point away from you, and highlights blow up into single white dots.
vec3 facing(vec3 n, vec3 v) { return normalize(n + v * max(0.015 - dot(n, v), 0.0)); }

// Where the surface turns faster than the pixels can follow, one glint must stand for many: spread it out.
float settle(float rough, vec3 n) {
	vec3 a = dFdx(n), b = dFdy(n); float r2 = rough * rough;
	return sqrt(sqrt(clamp(r2 * r2 + min(0.5 * (dot(a, a) + dot(b, b)), 0.25), 0.0, 1.0)));
}

// The rooms that were under the lake: middle and half size, how high the floor is, and what colour the walls were before they were last whitened.
const vec4 HALL[7] = vec4[](vec4(36.5, -3.6, 4.0, 4.5), vec4(-20.6, -52.0, 4.5, 4.0), vec4(-18.8, 31.2, 4.5, 3.5), vec4(2.4, 31.2, 4.8, 3.5), vec4(31.0, 43.4, 4.0, 4.5), vec4(1.2, -17.6, 8.6, 5.4), vec4(-9.6, -17.2, 3.4, 3.4));
const vec4 WAS[7] = vec4[](vec4(0.52, 0.30, 0.15, -17.5), vec4(0.30, 0.40, 0.31, -10.5), vec4(0.55, 0.36, 0.27, -21.5), vec4(0.50, 0.42, 0.20, -21.5), vec4(0.42, 0.33, 0.20, -25.0), vec4(0.33, 0.40, 0.46, -17.5), vec4(0.45, 0.36, 0.24, -17.5));
// How much of the sky is left to the ground just beside what stands on it (tools/touch.py).
float touch(vec3 wp, vec3 n) {
	vec2 at = wp.xz; if (wp.y < -5.0) for (int i = 0; i < 5; i++) if (wp.y > WAS[i].w + 2.0 && max(abs(wp.x - HALL[i].x), abs(wp.z - HALL[i].y)) < 4.8) at += (i < 4 ? vec2(20.0 + 10.0 * float(i), -90.0) : vec2(40.0, -80.0)) - HALL[i].xy;          // upstairs has a map of its own
	if (abs(wp.y + 16.69) < 0.2 && distance(wp.xz, vec2(19.5, 3.6)) < 3.4) at += vec2(30.5, -83.6);          // and so has the bandstand
	vec2 q = (at + vec2(62.0, 98.0)) / vec2(124.0, 162.0); float f = texture(g_touch, q).r;
	if (n.y < 0.5 || abs(q.x - 0.5) > 0.499 || abs(q.y - 0.5) > 0.499) return 1.0;
	vec4 up = vec4(wp.y + 30.0) - (textureGather(g_touch, q, 2) * 65280.0 + textureGather(g_touch, q, 3) * 255.0) * 40.0 / 65535.0, k = smoothstep(vec4(-0.12), vec4(-0.05), up) * smoothstep(vec4(0.045), vec4(0.020), up);
	vec2 w = fract(q * vec2(2480.0, 3240.0) - 0.5); return mix(1.0, f, 0.9 * mix(mix(k.w, k.z, w.x), mix(k.x, k.y, w.x), w.y));          // the floor it is above, in the four squares round about: by one alone the shade ends at a stroke
}

int hall(vec3 wp, vec3 n, out float deep) {
	deep = 0.0;
	for (int i = 0; i < 7; i++) { vec2 at = abs(wp.xz - HALL[i].xy), to = abs(wp.xz + n.xz * 0.5 - HALL[i].xy); deep = -0.12 - max(at.x - HALL[i].z, at.y - HALL[i].w); if (deep > 0.0 && max(to.x - HALL[i].z, to.y - HALL[i].w) < 0.0) return i; }
	return -1;
}
float gone(vec2 q, float h) { return texture(g_noise, q * 0.062).r * 0.62 + texture(g_noise, q * 0.21 + 0.3).g * 0.20 + texture(g_noise, q * 0.9).r * 0.055 + texture(g_noise, q * 3.1).g * 0.022 + 0.085 * exp(-max(h, 0.0) * 0.8) - 0.012 * max(h - 2.6, 0.0); }          // a few big places, low down for the most part
vec3 drowned(vec3 c, vec3 wp, vec3 n, int i, vec4 fine, inout vec3 nn) {
	bool side = abs(n.x) > abs(n.z); vec2 q = vec2((side ? wp.z : wp.x) + float(i) * 7.3 + (side ? 3.1 : 0.0) + sign(n.x + n.z) * 2.7, wp.y); vec3 along = side ? vec3(0.0, 0.0, 1.0) : vec3(1.0, 0.0, 0.0);
	float h = wp.y - WAS[i].w, px = max(fwidth(q.x), fwidth(q.y)), dry = smoothstep(5.8, 2.2, h);
	// each evening the lake went down past here, and left a line. They are as level as it was
	float w = (fine.g - 0.5) * 0.020, e = px + 0.004; vec3 stain = vec3(1.0);
	const float mark[5] = float[](1.42, 1.93, 2.31, 3.05, 4.10);
	for (int j = 0; j < 5; j++) { float d = h - mark[j] + w, there = smoothstep(0.32, 0.50, texture(g_noise, vec2(q.x * 0.21, float(j) * 0.37)).g); stain *= mix(vec3(1.0), vec3(0.962, 0.958, 0.925), smoothstep(e, -e, d)); stain *= 1.0 - 0.17 * there * smoothstep(0.011 + e, 0.004, abs(d)); }
	// and what ran down afterwards, from the beams and the sills
	float run = texture(g_noise, vec2(q.x * 0.85, q.y * 0.045)).g * 0.62 + texture(g_noise, vec2(q.x * 3.1, q.y * 0.10)).r * 0.38; stain *= mix(vec3(1.0), vec3(0.72, 0.70, 0.56), smoothstep(0.58, 0.74, run) * 0.75);
	// where the wet got behind it, the plaster fell off the bricks: first the smooth coat, then the rough one
	float g = gone(q, h), ge = 0.0012 + min(px * 0.3, 0.02); vec2 up = vec2(gone(q + vec2(0.03, 0.0), h) - g, gone(q + vec2(0.0, 0.03), h) - g) / 0.03; up /= max(length(up), 0.02);
	// round about there the last whitening has come off in scales, and the colour before it shows
	float sc = 0.40 + (g - 0.50) * 1.25 + (texture(g_noise, q * 0.047 + 0.6).b - 0.5) * 0.55 + (texture(g_noise, q * 0.17 + 0.1).g - 0.5) * 0.30 + (texture(g_noise, q * 0.9).r - 0.5) * 0.10 + (texture(g_noise, q * 4.3).g - 0.5) * 0.05, se = 0.004 + min(px * 0.6, 0.04), old = smoothstep(0.645 - se, 0.645 + se, sc);
	c = mix(c, WAS[i].rgb * (0.90 + 0.25 * fine.r), old * 0.62); c *= 1.0 - 0.16 * smoothstep(0.014 + se, 0.0, abs(sc - 0.650));
	float rough = smoothstep(0.635 - ge, 0.635 + ge, g), bare = smoothstep(0.652 - ge, 0.652 + ge, g);
	vec2 b = q / vec2(0.238, 0.079); b.x += 0.5 * mod(floor(b.y), 2.0) + (fine.r - 0.5) * 0.05; vec2 id = floor(b), f = fract(b); float edge = min(min(f.x, 1.0 - f.x) * 0.238, min(f.y, 1.0 - f.y) * 0.079), joint = mix(smoothstep(0.0085 + px, 0.0055, edge), 0.24, smoothstep(0.012, 0.035, px)); vec4 one = texture(g_noise, id * vec2(0.1371, 0.2173), 0.0);
	vec3 brick = mix(vec3(0.270, 0.095, 0.055), vec3(0.440, 0.205, 0.115), one.r) * (0.75 + 0.5 * fine.g); brick = mix(brick, vec3(0.150, 0.075, 0.060), step(0.86, one.b)); brick = mix(brick, vec3(0.36, 0.32, 0.25) * (0.75 + 0.4 * fine.b), joint);
	c = mix(c, vec3(0.375, 0.315, 0.235) * (0.72 + 0.55 * fine.b), rough); c = mix(c, brick, bare);
	float lip = smoothstep(0.006, 0.0, abs(g - 0.635)) * 0.8 + smoothstep(0.006, 0.0, abs(g - 0.652)), over = smoothstep(0.018, 0.0, g - 0.652) * bare * smoothstep(-0.2, 0.9, -up.y);          // a step at each edge: it catches the light below, and shades the bricks from above
	nn = normalize(nn + (along * up.x + vec3(0.0, up.y, 0.0)) * lip * 0.75 * smoothstep(0.03, 0.004, px) + vec3(0.0, (f.y - 0.5) * -0.30, 0.0) * smoothstep(0.02, 0.006, edge) * bare * smoothstep(0.012, 0.003, px)); c *= 1.0 - 0.45 * over;
	// and the rest is cracked
	vec4 md = texture(g_mud, (q + (fine.rb - 0.5) * 0.10) / vec2(4.6, 3.1)); float crack = (1.0 - md.b) * smoothstep(0.60, 0.70, texture(g_noise, q * 0.075 + 0.5).a) * (1.0 - bare) * smoothstep(0.030, 0.006, px); c *= 1.0 - 0.34 * crack;
	return c * stain;
}

// Behind the glass of a house nobody opens there is no room: the pane works out what you would see in one. All in the wall's own metres: x along it from the middle
// of the window, y up from the floor, z into the house. id: how far across the pane, whose house, and how wide the window is.
void block(vec3 o, vec3 d, vec3 lo, vec3 hi, vec3 tone, inout float q, inout vec3 m, inout vec3 c) {
	vec3 a = (lo - o) / d, b = (hi - o) / d, u = min(a, b), w = max(a, b); float i = max(u.x, max(u.y, u.z));
	if (i > min(w.x, min(w.y, w.z)) || i < 0.0 || i > q) return;
	q = i; m = i == u.x ? vec3(-sign(d.x), 0.0, 0.0) : i == u.y ? vec3(0.0, -sign(d.y), 0.0) : vec3(0.0, 0.0, -1.0); c = tone;
}
vec3 parlour(vec3 wp, vec3 n, vec3 eye, vec3 id, float h, vec3 sky, inout float glass, inout float film) {
	vec3 to = normalize(vec3(n.x, 0.0, n.z)), t = vec3(to.z, 0.0, -to.x), ray = wp - eye; float far = length(ray), px = 0.0012 * far; ray /= far;
	float w = id.b * 2.0, no = floor(id.g * 255.0 + 0.5), s1 = fract(no * 0.618), s2 = fract(no * 0.3819 + 0.2), s3 = fract(no * 0.7549 + 0.6), high = w < 0.9 ? 1.05 : w > 0.98 ? 2.05 : 1.35, sill = w < 0.9 ? 1.0 : w > 0.98 ? 0.08 : 0.95;
	vec3 o = vec3((id.r - 0.5) * w, h, 0.0), d = vec3(dot(ray, t), ray.y, max(-dot(ray, to), 0.03)); d.xy += (step(0.0, d.xy) - 0.5) * 2e-4;
	vec2 pane = vec2(step(0.0, o.x), (h - sill) / high); float up = step(0.36, pane.y) + step(0.70, pane.y), luck = fract(sin(no * 7.1 + pane.x * 3.7 + up * 11.3) * 43.7);          // here and there a pane has gone, but for what the putty held
	vec2 e = vec2(min(abs(o.x), w * 0.5 - abs(o.x)), high * min(abs(pane.y - 0.36), min(abs(pane.y - 0.70), min(pane.y, 1.0 - pane.y)))); vec2 tooth = texture(g_noise, vec2(o.x, h) * 0.9 + s1).rg;
	if (luck < 0.17) {                               // it broke in points, straight from one to the next
		vec2 mid = vec2((pane.x - 0.5) * w * 0.5, (up < 0.5 ? 0.18 : up < 1.5 ? 0.53 : 0.85) * high), z = (vec2(o.x, h - sill) - mid) / vec2(w * 0.25, high * 0.17); float a = (atan(z.y, z.x) / 6.2832 + 0.5) * 11.0, i = floor(a);
		vec2 l = fract(sin(vec2(i, mod(i + 1.0, 11.0)) * 12.99 + luck * 91.0) * 437.5) * 0.85 + 0.30; vec2 c0 = l.x * cos(vec2(0.0, 1.5708) - i * 0.5712), c1 = l.y * cos(vec2(0.0, 1.5708) - (i + 1.0) * 0.5712); z = -z; vec2 s = c1 - c0; float side = (s.x * (z.y - c0.y) - s.y * (z.x - c0.x)) / length(s) * w * 0.25;
		glass *= 1.0 - smoothstep(-px * 0.3 - 0.001, px * 0.3 + 0.001, side);
	}
	film += 0.26 * smoothstep(0.02, 0.085, length(max(vec2(0.085) - e, 0.0))) + 0.16 * smoothstep(0.30, 0.0, pane.y + 0.25 * (tooth.x - 0.5));          // thickest in the corners and along the bottom
	vec3 lo = vec3(-1.0 - 1.4 * s1, 0.0, 0.0), hi = vec3(1.0 + 1.4 * s2, 2.72, 2.7 + 1.5 * s3), wall = (mix(lo, hi, step(0.0, d)) - o) / d; float q = min(wall.x, min(wall.y, wall.z));
	vec3 m = q == wall.x ? vec3(-sign(d.x), 0.0, 0.0) : q == wall.y ? vec3(0.0, -sign(d.y), 0.0) : vec3(0.0, 0.0, -1.0), p = o + d * q, c; px = 0.0012 * (far + q) + 0.002;
	vec4 stain = textureLod(g_noise, (abs(m.y) > 0.5 ? p.xz : p.xy + p.z * vec2(1.0, 0.0)) * 0.23 + s2, 1.0), grit = textureLod(g_noise, (abs(m.y) > 0.5 ? p.xz : p.xy + p.z * vec2(1.0, 0.0)) * 1.3 + s1, 1.0);
	if (m.y > 0.5) c = mix(vec3(0.20, 0.135, 0.085) * (0.8 + 0.4 * fract(floor(p.x / 0.19) * 0.618)) * smoothstep(0.0, 0.008 + px, abs(fract(p.x / 0.19) - 0.5) * -0.19 + 0.095), vec3(0.30, 0.245, 0.165), smoothstep(0.40, 0.56, stain.r * 0.7 + grit.g * 0.3));          // boards, and what settled on them
	else if (m.y < -0.5) c = mix(vec3(0.46, 0.43, 0.36) * (0.70 + 0.6 * stain.g), vec3(0.15, 0.10, 0.065), smoothstep(px, -px, abs(fract(p.z / 0.62) - 0.5) * 0.62 - 0.05));
	else {
		vec2 a = m.z < -0.5 ? p.xy : vec2(p.z, p.y);
		vec3 paper = s1 < 0.2 ? vec3(0.52, 0.47, 0.34) : s1 < 0.4 ? vec3(0.27, 0.36, 0.34) : s1 < 0.6 ? vec3(0.46, 0.26, 0.20) : s1 < 0.8 ? vec3(0.28, 0.34, 0.45) : vec3(0.42, 0.40, 0.22);
		c = paper * (1.0 - 0.22 * smoothstep(px, -px, abs(fract(a.x / 0.17) - 0.5) * 0.17 - 0.028)); c = mix(c, vec3(0.50, 0.46, 0.38), smoothstep(0.60, 0.62, stain.b * 0.75 + grit.r * 0.25));
		c = mix(c, vec3(0.17, 0.12, 0.08), smoothstep(px, -px, a.y - 0.12)); c = mix(c, vec3(0.33, 0.25, 0.16), smoothstep(px, -px, abs(a.y - 0.95) - 0.022));
		if (m.z < -0.5) {
			float at = mix(lo.x + 0.75, hi.x - 0.75, s3 > 0.5 ? 0.0 : 1.0), x = a.x - at, leaf = max(abs(x) - 0.42, a.y - 2.02);          // a door that leads on into the house, and something in a frame
			c = mix(c, vec3(0.44, 0.38, 0.28), smoothstep(px, -px, leaf - 0.085)); vec2 b = abs(vec2(abs(x) - 0.20, abs(a.y - 1.05) - 0.45)) - vec2(0.13, 0.34); c = mix(c, vec3(0.19, 0.125, 0.075) * (1.0 + 0.35 * smoothstep(px, -px, abs(max(b.x, b.y)) - 0.012)), smoothstep(px, -px, leaf));
			vec2 f = abs(vec2(a.x - (at > 0.0 ? lo.x + 0.72 : hi.x - 0.72), a.y - 1.62)) - (s2 > 0.5 ? vec2(0.27, 0.19) : vec2(0.17, 0.23)); float g = max(f.x, f.y); c = mix(c, vec3(0.27, 0.18, 0.09), smoothstep(px, -px, g)); c = mix(c, mix(vec3(0.20, 0.22, 0.13), vec3(0.42, 0.42, 0.36), smoothstep(1.55, 1.68, a.y + 0.06 * grit.r)), smoothstep(px, -px, g + 0.045));
		}
		c *= mix(vec3(1.0), vec3(0.60, 0.56, 0.43), smoothstep(px, -px, a.y - 1.06 - 0.03 * grit.g)) * (1.0 - 0.25 * smoothstep(0.014 + px, 0.0, abs(a.y - 1.10)));          // the mud stood as high in here
	}
	vec3 oak = vec3(0.21, 0.135, 0.08) * (0.75 + 0.6 * s2); float x0 = (s1 - 0.5) * 0.9;
	if (s3 < 0.62) { block(o, d, vec3(x0 - 0.62, 0.71, 1.15), vec3(x0 + 0.62, 0.755, 1.92), oak * 1.25, q, m, c); for (int i = 0; i < 4; i++) { vec2 b = vec2(x0 + (float(i & 1) - 0.5) * 1.08, 1.21 + float(i >> 1) * 0.61); block(o, d, vec3(b.x - 0.032, 0.0, b.y), vec3(b.x + 0.032, 0.71, b.y + 0.065), oak, q, m, c); }
		block(o, d, vec3(x0 + 0.10, 0.755, 1.42), vec3(x0 + 0.21, 0.93, 1.53), vec3(0.42, 0.37, 0.28), q, m, c); }
	else { block(o, d, vec3(x0 - 0.55, 0.0, hi.z - 0.48), vec3(x0 + 0.55, 0.98, hi.z), oak, q, m, c); block(o, d, vec3(x0 - 0.58, 0.98, hi.z - 0.51), vec3(x0 + 0.58, 1.02, hi.z), oak * 1.3, q, m, c); block(o, d, vec3(x0 + 0.16, 1.02, hi.z - 0.32), vec3(x0 + 0.36, 1.34, hi.z - 0.16), vec3(0.24, 0.15, 0.08), q, m, c); }
	p = o + d * q; vec3 r = vec3(0.0, sill + high * 0.5, 0.0) - p; float r2 = dot(r, r); r /= sqrt(r2);
	vec3 lit = sky * (0.045 + 2.2 * w * high * max(dot(m, r), 0.0) * max(-r.z, 0.0) / (r2 * 1.3 + 0.7)), flame = vec3(0.0), g = g_flame.xyz - wp, f = vec3(dot(g, t) + o.x, g.y + h, -dot(g, to)); bool burns = g_flame.w > 0.5 && f.z < 0.0 && dot(g, g) < 60.0;
	if (burns) {                                    // held up to the window, your lantern throws the light of it across the room, bars and all
		vec3 z = f - p; float l = length(z); vec3 s = p + z * (p.z / (p.z - f.z)); float v = (s.y - sill) / high, k = 0.010 + 0.022 * p.z; vec2 in_ = vec2(w * 0.5 - 0.05 - abs(s.x), (0.5 - abs(v - 0.5)) * high - 0.05), bar = vec2(abs(s.x) - 0.025, high * min(abs(v - 0.36), abs(v - 0.70)) - 0.022);
		float open = smoothstep(-k, k, min(in_.x, in_.y)) * smoothstep(-k, k, min(bar.x, bar.y)); flame = vec3(1.0, 0.45, 0.12) * 1.35 * (g_flame.w - 1.0) * open * max(dot(m, z / l), 0.0) * pow(max(1.0 - pow(l / 9.0, 4.0), 0.0), 2.0) * pow(l, -0.85);
	}
	c *= lit + flame;
	if (s2 < 0.6) {                                    // what is left of the curtains
		vec3 a = o + d * (0.06 / d.z); float side = a.x > 0.0 ? s1 : s3, rag = texture(g_noise, vec2(a.x * 0.8 + s1, a.y * 0.30)).g, in_ = w * 0.5 - abs(a.x) - w * (0.10 + 0.24 * side) * (0.75 + 0.5 * rag + 0.25 * smoothstep(sill, sill + high, a.y)), foot = sill + high * (0.05 + 0.75 * fract(side * 5.3)) + 0.7 * (textureLod(g_noise, vec2(a.x * 0.42, s2), 0.0).r - 0.5) + 0.05 * (textureLod(g_noise, vec2(a.x * 2.1, s2), 0.0).g - 0.5) - a.y;
		float there = smoothstep(px, -px, max(in_, foot)); vec3 cl = (s3 < 0.35 ? vec3(0.40, 0.17, 0.12) : s3 < 0.7 ? vec3(0.44, 0.40, 0.30) : vec3(0.18, 0.26, 0.30)) * (0.62 + 0.38 * sin(a.x * 95.0 + 5.0 * rag)) * (0.8 + 0.4 * rag);
		vec3 lamp = vec3(0.0); if (burns) { float l = length(g); lamp = vec3(1.0, 0.45, 0.12) * (g_flame.w - 1.0) * max(-f.z / l, 0.0) * pow(max(1.0 - pow(l / 9.0, 4.0), 0.0), 2.0) * pow(max(l, 0.2), -0.85); }
		c = mix(c, cl * (sky * 0.42 + lamp), there);
	}
	return c;
}

struct Paint { vec3 albedo; vec3 normal; float rough; vec3 emit; float wet; };

// op, on: where the pattern is read. Things that move carry theirs with them, and finer.
Paint paint_at(vec3 wp, vec3 n, vec3 op, vec3 on, vec3 eye, vec4 col, vec2 baked, vec2 kind, bool lake) {
	Paint o; int k = int(kind.x + 0.5);
	col = clamp(col, 0.0, 1.0); baked = clamp(baked - 0.5 * fwidth(baked), 0.0, 2.0); col.a = max(col.a - 0.5 * fwidth(col.a), 0.0);          // the same rim can overshoot what was baked
	vec3 c = col.rgb * col.rgb; float lamp = col.a * col.a * 4.0;
	vec4 broad = tri(g_noise, op * 0.11, on), fine = tri(g_noise, op * 0.63, on);
	float tint = 1.0, buried = 0.0; o.rough = 0.9; o.normal = n;
	float up = smoothstep(0.55, 0.9, n.y), film = 1.0, glass = 1.0; bool behind = k == 9 && kind.x > 9.15;
	if (behind) { film = 0.03 + 0.17 * smoothstep(0.40, 0.85, broad.r * 0.55 + fine.g * 0.45) + 0.03 * fine.b; c = vec3(0.34, 0.29, 0.205); }
	if (k == 1) {                                   // plaster: clouded, streaked by rain
		tint = 0.93 + 0.10 * (broad.r - 0.5) + 0.035 * smoothstep(0.52, 0.55, broad.b * 0.75 + fine.g * 0.25) - 0.05 * smoothstep(0.60, 0.63, broad.a * 0.7 + fine.r * 0.3);
		float deep; int in_ = lake && abs(n.y) < 0.75 ? hall(wp, n, deep) : -1; if (in_ >= 0) { vec3 b = n; float w = smoothstep(0.70, 0.50, abs(n.y)) * smoothstep(0.0, 0.04, deep); c = mix(c, drowned(c, wp, n, in_, fine, b), w); o.normal = normalize(mix(n, b, w)); }          // begun at a stroke, round the head of a door, it would show a row of dots
	} else if (k == 2) tint = 0.74 + 0.30 * broad.g + 0.36 * (fine.r - 0.5) + 0.12;
	else if (k == 3 || k == 13) {
		vec2 q = cut_end(vec2(kind.y, (kind.x - float(k)) * 10.0)); vec3 g = grain(q, max(fwidth(q.x), fwidth(q.y)));
		tint = g.x * (1.0 - 0.6 * g.z); o.rough = 0.78;
		if (k == 13) {                                   // paint: brush marks, then flaking off along the grain
			float kept = lake && wp.y > 0.6 ? 0.040 + 0.045 * smoothstep(1.5, 2.1, wp.y) * smoothstep(4.4, 3.5, wp.y) : 0.0;             // somebody still paints the boathouse, but not down where the brooms go, nor up a ladder
			// it goes where rain sits, where boots reach and where the lake has been at it: a few big places, each with a rim of primer. The rest is whole
			vec4 patch_ = texture(g_noise, q * 0.11), spot = texture(g_noise, q * 0.63);          // each board flakes by itself: a bare place stops at the joint
			float worn = patch_.r * 0.46 + spot.r * 0.30 + texture(g_noise, vec2(q.x * 0.42, q.y * 1.5)).r * 0.20 + (0.5 - g.y) * 0.03 + 0.045 * up - kept, e = 0.003 + min(fwidth(worn), 0.03);
			float off = smoothstep(0.545 - e, 0.545 + e, worn), prime = smoothstep(0.527 - e, 0.527 + e, worn), lip = smoothstep(0.012 + e, 0.0, worn - 0.545) * off;
			vec3 coat = c * (0.95 + 0.20 * (g.x - 0.74)) * (0.88 + 0.24 * patch_.g); c = mix(mix(coat, c * 0.30 + vec3(0.33, 0.29, 0.235), prime), vec3(0.225, 0.175, 0.125) * g.x * (1.0 - 0.45 * lip), off); tint = 1.0 - 0.5 * g.z * off; o.rough = mix(0.55, 0.85, off);
		}
	}
	else if (k == 14) {                              // timber years in the lake: silver outside, split along the grain, its fibres standing up
		vec2 q = cut_end(vec2(kind.y, (kind.x - 14.0) * 10.0)); vec4 w = texture(g_drift, q / vec2(2.4, 0.6));
		vec3 px = dFdx(wp), py = dFdy(wp); vec2 qx = dFdx(q), qy = dFdy(q); float det = sign(qx.x * qy.y - qy.x * qx.y);          // which way the grain runs on this facet
		vec3 al = (px * qy.y - py * qx.y) * det, ac = (py * qx.x - px * qy.x) * det; al -= n * dot(al, n); ac -= n * dot(ac, n);
		vec3 cut = al / max(length(al), 1e-9) * (w.r - 0.5) * 2.0 + ac / max(length(ac), 1e-9) * (w.g - 0.5) * 3.1; cut *= smoothstep(0.009, 0.0024, length(vec2(qx.y, qy.y))) * smoothstep(1.5e-5, 5e-5, length(vec2(qx.y, qy.y)));          // on a board's thin edge there is no across, only rounding, and its sign flips from dot to dot
		 o.normal = normalize(n + cut * inversesqrt(1.0 + dot(cut, cut) * 1.6));          // never so steep that the far side of a crack catches a lamp
		c = mix(c, vec3(dot(c, vec3(0.34))) * vec3(1.16, 1.12, 1.04), 0.62 * smoothstep(0.30, 0.62, texture(g_noise, vec2(q.x * 0.16, q.y * 0.55)).b));       // silver, but not everywhere
		tint = (0.62 + 0.62 * w.a + 0.36 * (broad.g - 0.5)) * (0.16 + 0.84 * w.b); o.rough = 0.96;
	}
	else if (k == 15) {                              // rope: three strands laid one way, each spun of yarns that go the other
		float s = (kind.y + (kind.x - 15.0) * 1.1111) * 3.0, fw = fwidth(s), near = smoothstep(0.75, 0.30, fw), a = fract(s) - 0.5;
		vec3 px = dFdx(wp), py = dFdy(wp), r1 = cross(py, n), r2 = cross(n, px); vec3 g = (r1 * dFdx(s) + r2 * dFdy(s)) * sign(dot(px, r1)); g /= max(length(g), 1e-9);
		float yarn = sin(6.2832 * (a * 4.0 - kind.y * 5.5)), fine_ = smoothstep(0.14, 0.05, fw);
		o.normal = normalize(n + g * near * (a * 2.3 + yarn * 0.22 * fine_));
		tint = mix(0.80, (0.22 + 0.88 * smoothstep(0.5, 0.26, abs(a))) * (1.0 + 0.16 * yarn * fine_), near) * (0.78 + 0.44 * broad.g); o.rough = 0.95;
	}
	else if (k == 4) {                               // tiles from more than one kiln and more than one century: brown, bleached or red, and lichen where the sun is seldom
		tint = 0.82 + 0.36 * broad.b; o.rough = 0.8;
		if (lake && c.r > c.b * 1.5) {
			vec4 old = textureLod(g_noise, wp.xz * 0.0145 + 0.21, 0.0); float g = dot(c, vec3(0.33)); c = mix(c, g * vec3(1.55, 0.86, 0.60), 0.60 * smoothstep(0.56, 0.68, old.r)); c = mix(c, g * vec3(1.62, 1.12, 0.76) + 0.045, 0.55 * smoothstep(0.55, 0.66, old.g));
			float grey = broad.r * 0.42 + texture(g_noise, wp.xz * 0.33 + wp.y * 0.21).g * 0.36 + fine.g * 0.22 + 0.10 * smoothstep(0.2, -0.5, dot(n.xz, g_sun.xz)) + 0.14 * (old.b - 0.5); c = mix(c, mix(vec3(0.36, 0.34, 0.25), vec3(0.43, 0.36, 0.16), smoothstep(0.5, 0.6, fine.b)) * (0.8 + 0.4 * fine.r), 0.50 * smoothstep(0.625, 0.665, grey));
		}
	}
	else if (k == 5) {
		c = silt(c, wp, broad, fine, n, o.normal);
		float drowned = smoothstep(0.7, -0.3, wp.y) * max(max(smoothstep(58.0, 74.0, wp.z), smoothstep(-60.0, -68.0, wp.z)), max(smoothstep(46.0, 62.0, wp.x), smoothstep(-60.0, -70.0, wp.x)));
		if (drowned > 0.0) {                             // every level the lake ever stood at cut its own small step, and left a line of shells on the lip
			c = mix(c, fields(c, wp.xz, 1.0), 0.62 * drowned * smoothstep(58.0, 74.0, wp.z));
			drowned *= smoothstep(0.05, 0.13, length(n.xz)); float ty = (wp.y + (broad.r - 0.5) * 0.05 + (textureLod(g_noise, wp.xz * 0.008, 3.0).g - 0.5) * 1.1) / 1.25, id = fract(floor(ty) * 0.618), f = fract(ty), fw = fwidth(ty), away = distance(wp, eye), near = smoothstep(0.9, 0.3, fw) * drowned * (0.45 + 0.55 * id) * mix(1.0, 0.35, smoothstep(35.0, 100.0, away));          // far off they are only a tone, or the whole bed is planks
			vec3 down = vec3(n.x, 0.0, n.z) / max(length(n.xz), 0.02); float riser = smoothstep(0.0, 0.14 + fw, f) * smoothstep(0.32 + fw, 0.20, f), lip = smoothstep(0.24, 0.30, f) * smoothstep(0.46 + fw, 0.32, f) * smoothstep(0.30, 0.55, fine.g * 0.6 + broad.b * 0.4);
			o.normal = normalize(o.normal + (down * 0.5 - vec3(0.0, 0.2, 0.0)) * riser * near);
			c *= 1.0 - 0.24 * riser * near; c = mix(c, vec3(0.64, 0.57, 0.44), 0.72 * lip * near);
			// and what ran out of it when it fell, cut its way down to the river: runnels that join as they go
			vec2 dn = smoothstep(58.0, 74.0, abs(wp.z)) + 0.001 > smoothstep(46.0, 62.0, abs(wp.x)) ? wp.xz : wp.zx; vec2 wv = textureLod(g_noise, vec2(dn.x * 0.006, dn.y * 0.011), 2.0).rg - 0.5; float u = dn.x + wv.x * 26.0 + (textureLod(g_noise, dn * 0.05, 1.0).g - 0.5) * 3.0;
			float r1 = abs(fract(u / 21.0) - 0.5) * 21.0, r2 = abs(fract((u + wv.y * 40.0) / 13.0 + 0.3) - 0.5) * 13.0, cut = max(smoothstep(0.75 + fwidth(u), 0.25, r1), 0.7 * smoothstep(0.45 + fwidth(u), 0.12, r2)) * drowned;
			c *= 1.0 - 0.42 * cut;
		}
		c = mix(c, fields(c, wp.xz, smoothstep(60.0, 220.0, distance(wp, eye))), smoothstep(1.2, 2.6, wp.y + broad.g) * smoothstep(110.0, 130.0, abs(wp.z - 55.0)));
	} else if (k == 10) {
		// read a little soft: joints a pixel wide crawl when you turn your head
		vec3 bare = c; float run; vec4 cb = paving(wp.xz, run); float seed = fract(cb.a * 7.3), far = smoothstep(0.004, 0.05, fwidth(wp.x) + fwidth(wp.z));
		c = seed < 0.42 ? vec3(0.44, 0.355, 0.255) : seed < 0.74 ? vec3(0.36, 0.335, 0.300) : seed < 0.93 ? vec3(0.300, 0.300, 0.300) : vec3(0.47, 0.30, 0.215);
		c = mix(c, vec3(0.40, 0.335, 0.265), 0.15 + 0.5 * far); if (run > 0.5) c = vec3(0.52, 0.455, 0.355); if (run < -0.5) c *= 0.72;
		float hush = smoothstep(0.42, 0.62, texture(g_noise, wp.xz * 0.019 + 0.57).g + (broad.r - 0.5) * 0.14 - 0.22 * smoothstep(0.75, 0.45, baked.x)) * step(abs(run), 0.5); cb = mix(cb, vec4(cb.rg * 0.62, mix(cb.b, 0.66, 0.42), 0.5 + (cb.a - 0.5) * 0.6), hush); c = mix(c, vec3(0.37, 0.315, 0.255), 0.3 * hush);          // trodden smooth in the open, its joints full: not every stone speaks up
		c *= (0.24 + 0.84 * smoothstep(0.05, 0.85, cb.b)) * (0.84 + 0.30 * cb.a) * (0.84 + 0.32 * broad.r); o.normal = normalize(n + vec3(cb.r, 0.0, cb.g) * 1.15);
		// moss in the damp of the walls and in the joints, then silt: each lies as high as it has settled, and the taller stones stand out of it
		float deep = kind.y * 1.75 - 0.60 + (broad.b - 0.5) * 0.85 + (fine.r - 0.5) * 0.20, crisp = 0.05 + 0.25 * far, damp = 1.0 - baked.x;
		float moss = smoothstep(-crisp, crisp, 0.30 * smoothstep(0.42, 0.62, broad.a * 0.5 + broad.g * 0.5) + 0.75 * smoothstep(0.25, 0.75, damp) + (fine.g - 0.5) * 0.5 - cb.b), mud = smoothstep(-crisp, crisp, deep - cb.b);
		vec4 soft_ = texture(g_noise, wp.xz * 0.16 + 0.2, 1.0); float patch_ = soft_.g; vec3 green = mix(vec3(0.135, 0.165, 0.060), vec3(0.205, 0.225, 0.080), smoothstep(0.44, 0.50, patch_)); green = mix(green, vec3(0.285, 0.275, 0.115), smoothstep(0.62, 0.67, patch_));
		vec4 md = texture(g_mud, wp.xz / 1.35); float dry = smoothstep(0.33, 0.62, soft_.a * 0.62 + broad.r * 0.38 - 0.22 * damp + (md.a - 0.5) * 0.10) * smoothstep(0.02, 0.38, deep - cb.b) * smoothstep(0.02, 0.30, wp.y - g_water), gap = (1.0 - md.b) * smoothstep(0.35, 0.8, dry);          // where it lay deep and the sun got at it, it has cracked into plates
		vec3 bed = mix(vec3(0.275, 0.222, 0.150), vec3(0.430, 0.342, 0.225), dry) * (1.0 + (md.a - 0.5) * 0.40 * dry) * (1.0 - 0.60 * gap); bed *= 1.0 - 0.30 * smoothstep(0.16, 0.0, deep - cb.b);           // a darker rim, where it's thin and wet
		vec3 swell = vec3(fine.r - 0.5, 0.0, fine.g - 0.5) * 0.45; float grown = (1.0 - dry) * smoothstep(0.63, 0.66, texture(g_noise, wp.xz * 0.075 + 0.6, 1.0).r * 0.66 + soft_.b * 0.20 + fine.r * 0.05 + damp * 0.26) * smoothstep(0.08, 0.4, deep - cb.b);
		c = mix(c, green, moss * 0.88); c = mix(c, mix(bed, green, grown), mud);
		o.normal = normalize(mix(mix(o.normal, normalize(n + swell), moss * 0.6), normalize(n + swell * (0.35 + 1.2 * grown) + vec3(md.r - 0.5, 0.0, md.g - 0.5) * 1.1 * smoothstep(0.35, 0.8, dry) * (1.0 - 0.7 * far)), mud));
		buried = smoothstep(0.80, 0.97, kind.y);
		if (buried > 0.0) { vec3 sn; c = mix(c, silt(bare, wp, broad, fine, n, sn), buried); o.normal = normalize(mix(o.normal, sn, buried)); }          // where the paving ends it lies as deep in mud as what's beside it, and has to be the same mud
	} else if (k == 12) {
		bool side = abs(n.x) > abs(n.z); vec2 q = abs(n.y) > 0.7 ? wp.xz : vec2(side ? wp.z : wp.x, -wp.y); bool vault = kind.y > 5.0, field = kind.y < -0.5; if (vault) q = vec2(wp.x, kind.y);
		vec3 run_ = normalize(vec3(-n.z, 1e-4, n.x)); if (field) { q = abs(n.y) > 0.7 ? wp.xz : vec2(-kind.y, -wp.y); run_ *= sign(dFdx(q.x) * dot(dFdx(wp), run_) + dFdy(q.x) * dot(dFdy(wp), run_)); q = q * vec2(2.3, 2.7) + (fine.rg - 0.5) * 0.05; }                    // a field wall: whatever stones there were, measured along it
		vec4 st = texture(g_ashlar, q * 0.25, 0.4); vec2 t = (st.rg - 0.5) * (field ? 0.8 : 1.5);
		o.normal = normalize(n + (vault ? vec3(t.x, 0.0, 0.0) + cross(n, vec3(1.0, 0.0, 0.0)) * t.y : abs(n.y) > 0.7 ? vec3(t.x, 0.0, t.y) : field ? run_ * t.x - vec3(0.0, t.y, 0.0) : vec3(side ? 0.0 : t.x, -t.y, side ? t.x : 0.0)));
		tint = (0.36 + 0.78 * smoothstep(0.1, 0.85, st.b)) * (0.72 + 0.36 * st.a + 0.22 * broad.r); c *= mix(vec3(0.93, 0.97, 1.05), vec3(1.10, 1.0, 0.86), fract(st.a * 5.3));
		if (field) { float lump = texture(g_noise, q * vec2(0.09, 0.16)).g * 0.6 + broad.g * 0.4; c *= mix(vec3(0.42, 0.47, 0.53), vec3(1.02, 0.99, 0.92), smoothstep(0.34, 0.66, lump)); }          // greyer than a house, and still patchy from across the valley
		if (abs(kind.y) < 0.5 && n.z > 0.8 && min(min(abs(wp.z - 36.1), abs(wp.z + 22.9)), abs(wp.z + 58.9)) < 0.16) {          // below every spout, what has seeped round it: lime down the middle, black damp either side
			float foot = wp.z > 0.0 ? -25.0 : wp.z > -40.0 ? -17.5 : -10.5, v = foot + 0.86 - wp.y, u = abs(fract((wp.x + 33.5) / 4.6 + 0.5) - 0.5) * 4.6 + (texture(g_noise, vec2(wp.x * 1.7, wp.y * 0.35)).r - 0.5) * 0.16, w = 0.07 + 0.13 * v;
			float on_ = smoothstep(-0.02, 0.06, v); c = mix(c, c * vec3(0.36, 0.40, 0.33), on_ * smoothstep(w * 2.6, w * 1.1, u) * 0.75); c = mix(c, vec3(0.60, 0.57, 0.47) * (0.8 + 0.4 * fine.r), on_ * smoothstep(w, w * 0.35, u + (fine.g - 0.5) * 0.10) * smoothstep(1.0, 0.25, v) * 0.75);
		}
	} else if (k == 7) {
		o.rough = lake ? 0.45 : 0.30 + 0.34 * fine.r; tint = lake ? 0.85 + 0.3 * fine.r : 0.80 + 0.20 * fine.g + 0.22 * broad.r;
		float near_ = lake && op.y < 0.5 ? smoothstep(0.0040, 0.0010, length(fwidth(op))) * smoothstep(0.20, 0.10, max(c.r, max(c.g, c.b))) : 0.0;          // what's enamelled, or has never been under, keeps its face
		if (near_ > 0.0) {                             // iron cast in sand, and painted: up close it has the sand's grain, and small places where the paint has let go
			vec4 sand = tri(g_noise, op * 17.0, on), chip = tri(g_noise, op * 3.7, on); float off = smoothstep(0.655, 0.675, chip.r * 0.62 + fine.b * 0.26 + sand.g * 0.12), lip = smoothstep(0.630, 0.655, chip.r * 0.62 + fine.b * 0.26 + sand.g * 0.12) - off;
			o.normal = normalize(o.normal + (sand.rgb - 0.5) * (0.26 + 0.30 * off) * near_); tint *= 1.0 + (sand.a - 0.5) * 0.30 * near_; c = mix(c, vec3(0.150, 0.062, 0.026) * (0.6 + 0.8 * sand.b), off * near_); c *= 1.0 + 0.55 * lip * near_; o.rough = mix(o.rough, 0.85, off * near_);
		}
	}
	else if (k == 6) {
		tint = 0.9 + 0.2 * fine.r; if (kind.x < 6.1 && kind.y > 0.0 && wp.y < -2.0 && wp.y > g_water) c = mix(c, vec3(0.120, 0.128, 0.072), 0.85 * smoothstep(0.018, 0.075, length(fwidth(wp))));          // a blade lying flat, seen from afar: less than a pixel of it, and it takes after what it lies on
		if (kind.x > 6.2) {                            // a whole bough of leaves in one skin: dabs of a leaf each, lapping, dark where you see in between them
			vec3 w = pow(abs(on), vec3(8.0)); w /= w.x + w.y + w.z; vec3 g = op * 0.40;
			vec4 a = texture(g_leaf, g.zy), b = texture(g_leaf, g.xz + 0.3), d = texture(g_leaf, g.xy + 0.6), l = a * w.x + b * w.y + d * w.z;
			vec3 tip = vec3(0.0, a.g - 0.5, a.r - 0.5) * w.x + vec3(b.r - 0.5, 0.0, b.g - 0.5) * w.y + vec3(d.r - 0.5, d.g - 0.5, 0.0) * w.z;
			o.normal = normalize(n + tip * 1.1); tint *= (0.30 + 0.92 * l.b) * (0.72 + 0.56 * l.a);
		}
	}
	else if (k == 0 && kind.y > 0.5) { vec4 g = texture(g_grit, op.xz * 1.6); tint = (0.72 + 0.34 * g.a + 0.22 * fine.r) * (0.80 + 0.24 * g.b); o.normal = normalize(n + vec3(g.r - 0.5, 0.0, g.g - 0.5) * 0.7); }          // a drift of silt on a sill or a floor
	else if (k == 11 && !lake) tint = 0.84 + 0.32 * fine.g;
	if (k == 11 && kind.x > 11.1) {                  // woven: threads over and under each other, some thicker than others
		vec3 w = abs(on); vec2 q = w.y > max(w.x, w.z) ? op.xz : w.x > w.z ? op.zy : op.xy; float pitch = kind.x > 11.22 ? 0.0034 : 0.0019, fw = length(fwidth(op));
		float near = smoothstep(0.55, 0.22, fw / pitch), mid = smoothstep(0.016, 0.004, fw);
		vec2 s = q / pitch, id = floor(s), a = fract(s) - 0.5; bool over = mod(id.x + id.y, 2.0) > 0.5; vec2 h = cos(a * 3.1416);
		float slub = over ? textureLod(g_noise, vec2(id.x * 0.071, s.y * 0.004), 0.0).r : textureLod(g_noise, vec2(id.y * 0.071 + 0.5, s.x * 0.004), 0.0).g;
		tint *= mix(1.0, 0.62 + 0.36 * (over ? h.x * (0.6 + 0.4 * h.y) : h.y * (0.6 + 0.4 * h.x)) + 0.28 * slub, near);
		tint *= 1.0 + (kind.x > 11.22 ? 0.5 : 0.26) * mid * (textureLod(g_noise, vec2(q.x * 11.0, q.y * 0.7), 0.0).r + textureLod(g_noise, vec2(q.x * 0.7 + 0.3, q.y * 11.0), 0.0).g - 1.0);
	}
	if ((k == 5 || k == 10) && kind.x - float(k) > 0.05) {          // silt heaped against a wall, over stones or mud: fine stuff, never trodden, and it dried down in steps
		float up_ = smoothstep(0.0, 0.45, (kind.x - float(k) - 0.1) * 2.5 + (fine.r - 0.5) * 0.5), hy = wp.y / 0.021 + broad.r * 1.6 + fine.g * 0.5, fw = fwidth(hy);
		vec3 heap = col.rgb * col.rgb * vec3(1.62, 1.50, 1.28) * (0.80 + 0.28 * fine.b + 0.16 * broad.g); heap *= 1.0 - 0.20 * smoothstep(0.55, 0.95, abs(fract(hy) * 2.0 - 1.0)) * smoothstep(0.7, 0.2, fw);
		c = mix(c, heap, up_); buried = max(buried, up_); o.normal = normalize(mix(o.normal, normalize(n + vec3(fine.r - 0.5, 0.0, fine.g - 0.5) * 0.35), up_));
	}
	c *= tint; o.wet = 0.0; float pool = 0.0;
	// with your nose to it: tool marks, pits and sand
	float rasp = k == 2 || k == 12 ? 1.0 : k == 10 ? 0.7 * (1.0 - buried) : k == 1 ? 0.42 : k == 4 ? 0.34 : 0.0;
	float close = rasp > 0.0 ? smoothstep(6.0, 1.5, distance(wp, eye)) : 0.0;
	float worn = smoothstep(2.5, 9.0, length(fwidth(on)) / max(length(fwidth(wp)), 1e-5));          // how tightly it curves, per metre
	if (close > 0.0) {
		vec3 w = pow(abs(on), vec3(6.0)); w /= w.x + w.y + w.z; vec3 g = op * 1.25;
		vec4 a = texture(g_grit, g.zy), b = texture(g_grit, g.xz), d = texture(g_grit, g.xy + 0.4), all = a * w.x + b * w.y + d * w.z;
		vec3 dent = (vec3(0.0, a.g - 0.5, a.r - 0.5) * w.x + vec3(b.r - 0.5, 0.0, b.g - 0.5) * w.y + vec3(d.r - 0.5, d.g - 0.5, 0.0) * w.z) * 1.5 * rasp * close;
		dent *= mix(0.2, 1.0, smoothstep(0.03, 0.38, abs(dot(n, normalize(eye - wp))))) * mix(1.0, 0.08, worn);          // seen edge-on, bumps hide one another; and a rounded edge has been worn smooth, or the marks stand along it like fur
		o.normal = normalize(o.normal + dent * inversesqrt(1.0 + dot(dent, dent) * 5.0));          // never so steep that a wall in shadow glints
		c *= mix(1.0, (k == 1 ? 1.0 : 0.45 + 0.90 * all.b) * (0.70 + 0.60 * all.a), sqrt(rasp) * close);
	}
	if (lake && wp.y < 2.0) {
		float edge = wp.y + (broad.g - 0.5) * 1.6 + (fine.r - 0.5) * 0.5;
		float below = smoothstep(0.35, -0.1, edge);
		float bleach = below * smoothstep(-2.4, -0.4, edge);               // the pale ring round every lake that is drawn down
		if (k != 6 && k != 9 && k != 8) {
			c = mix(c, vec3(dot(c, vec3(0.33))) * vec3(1.25, 1.2, 1.08) + 0.05, bleach * 0.5);
			if (k == 1 || k == 13 || k == 3 || k == 2 || k == 12) {            // mud stood this high in every street, dead level, and dried down in steps
				float foot = wp.x < -35.9 ? -99.0 : wp.z > 35.6 ? -25.0 : wp.z > 16.4 ? -21.5 : wp.z > -23.5 ? -17.5 : -10.5, h = wp.y - foot - 1.06 + (fine.g - 0.5) * 0.014 + (broad.g - 0.5) * 0.012, fw = fwidth(h) + 0.003, w = (1.0 - up) * below * (k == 1 ? 1.0 : 0.6);
				float under = smoothstep(fw, -fw, h), ring = smoothstep(0.012 + fw, 0.012, abs(h - 0.035)) * 0.55 + smoothstep(0.007 + fw, 0.007, abs(h - 0.105)) * 0.35 + smoothstep(0.010 + fw, 0.010, abs(h + 0.17)) * 0.45;
				vec3 mud = mix(vec3(0.66, 0.63, 0.50), vec3(0.47, 0.49, 0.36), smoothstep(-0.55, -0.60, h + (broad.r - 0.5) * 0.09));
				c *= mix(vec3(1.0), mud, under * w); c *= 1.0 - 0.20 * ring * w * smoothstep(0.30, 0.55, broad.b + fine.r * 0.3);
			}
			float moss = below * smoothstep(-1.6, -3.4, edge) * (1.0 - smoothstep(-13.0, -18.0, wp.y) * 0.5);
			float grow = smoothstep(0.42, 0.92, broad.r * 0.55 + broad.b * 0.25 + fine.g * 0.20 + 0.12 * n.y + 0.22 * (1.0 - baked.x));
			float damp = smoothstep(0.70, 0.25, baked.x) * smoothstep(0.03, 0.14, baked.x);                       // corners out of doors; a dark room isn't one
			if (k == 1 || k == 2 || k == 3 || k == 13) grow = smoothstep(0.66, 0.70, broad.r * 0.66 + fine.g * 0.16 + 0.30 * damp - (k == 1 ? 0.10 + 0.07 * smoothstep(1.3, 2.6, wp.y - (wp.x < -35.9 ? -99.0 : wp.z > 35.6 ? -25.0 : wp.z > 16.4 ? -21.5 : wp.z > -23.5 ? -17.5 : -10.5)) : 0.0)) * 0.8;                // on plaster it keeps to the damp and low down, and has an edge
			if (k != 5 && k != 10) grow *= smoothstep(0.05, 0.24, baked.x);                       // nothing green grows in the dark: not under floorboards, not behind a cupboard
			c = mix(c, vec3(0.085, 0.120, 0.052) * (0.6 + fine.r), moss * grow * (k == 1 ? 0.58 : k == 11 ? 0.20 : k == 10 ? 0.30 * buried : k == 5 ? 0.30 * (1.0 - buried) : 0.72));
			if (k != 0 || kind.y < 0.5) c = mix(c, c * vec3(0.62, 0.90, 0.92), smoothstep(-5.0, -26.0, wp.y) * 0.62);   // colour tells you depth
			if (k != 10 && k != 5 && k != 0) c = mix(c, vec3(0.33, 0.27, 0.17) * (0.7 + 0.5 * fine.b), up * below * (k == 3 || k == 13 || k == 2 ? smoothstep(0.58, 0.61, broad.r * 0.70 + fine.b * 0.17 + 0.14 * damp) * 0.72 : smoothstep(0.38, 0.72, broad.r * 0.62 + fine.b * 0.38) * (k == 11 ? 0.30 : 0.62)));
		}
		o.wet = smoothstep(0.35, -0.35, wp.y - g_wet + (broad.r - 0.5) * 1.4);
		if (k == 5 || k == 10) {                         // pools lie where the ground is low, and shrink for a while after the lake goes
			float low = basin(wp.xz, wp.y);
			float fw = min(fwidth(low), 0.05); pool = smoothstep(0.004 + fw, -0.004 - fw, low) * below * smoothstep(-0.03, 0.0, wp.y - g_water) * smoothstep(k == 5 ? 0.995 : 0.997, 0.9993, n.y);          // none on a slope: water runs down it; and none under water
			o.wet = max(o.wet * 0.85, max(pool, below * max(smoothstep(0.034, 0.022, low) * 0.95, smoothstep(0.11, 0.0, low) * 0.5)));
		}
	}
	c *= mix(1.0, k == 6 ? 0.8 : 0.60, o.wet);
	o.rough = mix(o.rough, mix(0.52, 0.22, smoothstep(0.3, 0.8, abs(n.y))), o.wet);      // water runs off a wall; it isn't a mirror
	if (k == 14) o.rough = max(o.rough, 0.74);
	if (k == 11) o.rough = max(o.rough, 0.84);                                                    // and cloth never shines, wet or dry
	float puddle = pool;
	vec2 rip = texture(g_noise, wp.xz * 0.35 + TIME * 0.012).rg - 0.5;
	o.normal = normalize(mix(o.normal, vec3(rip.x * 0.05, 1.0, rip.y * 0.05), puddle));
	o.rough = mix(o.rough, 0.06, puddle); c *= mix(1.0, 0.55, puddle);
	o.albedo = max(c, vec3(0.0));
	// light that doesn't come straight from the sun
	vec3 side = sky_base(normalize(vec3(o.normal.x, max(o.normal.y, 0.12), o.normal.z)));
	vec3 amb = mix(g_amb, side, 0.42) * (0.80 + 0.20 * o.normal.y);
	float sk = baked.x, deep_ = smoothstep(-16.0, -24.0, wp.y) * smoothstep(0.08, 0.35, sk); amb *= mix(vec3(1.0), vec3(0.68, 0.98, 1.08), deep_) * mix(vec3(1.0), vec3(0.76, 0.96, 1.18), smoothstep(0.24, 0.08, g_sun.y) * (1.0 - 0.6 * g_night));          // the further down, the more of the lake there is in the shade; and the lower the sun, the bluer
	vec3 e = c * (amb * (sk * (0.55 + 0.45 * sk) + 0.42 * sqrt(sk) * (1.0 - sk) * (1.0 - sk)) * 1.25 + g_bounce * baked.y * 1.9 * (1.0 - 0.5 * deep_) + vec3(1.0, 0.56, 0.23) * lamp * g_lamp);
	vec3 v = normalize(eye - wp);
	float fr = pow(1.0 - clamp(dot(o.normal, v), 0.0, 1.0), 4.0) * smoothstep(0.7, 0.2, length(fwidth(n)));          // an edge thinner than a pixel is no mirror
	vec3 r = reflect(-v, o.normal); float down = smoothstep(0.30, -0.25, r.y); r.y = k == 7 && lake ? max(r.y, 0.0) : abs(r.y);
	if (behind) { vec3 within = parlour(wp, n, eye, col.rgb, kind.y, amb * sk * 1.25 + g_bounce * baked.y * 0.8, glass, film); film *= glass; o.albedo *= film; e = e * film + within * (1.0 - film) * (1.0 - fr * glass); }
	float shine = behind ? glass * (0.045 + 0.90 * fr) * mix(0.30, 1.0, smoothstep(0.05, 0.40, r.y)) : k == 9 ? 0.16 + 0.84 * fr : k == 7 ? 0.16 + 0.5 * fr : o.wet * mix(0.02 + 0.22 * fr, 0.05 + 0.85 * fr, puddle);
	float gleam = k == 7 ? smoothstep(2.0, 3.2, c.g / max(c.b, 0.004)) * smoothstep(2.6, 2.1, c.r / max(c.g, 0.004)) : 0.0;                  // brass and gilt: bare, not enamelled
	if (k == 6) shine *= 0.28;          // weed is slimy, not glazed
	shine = mix(shine, (0.62 + 0.45 * fr) * (1.0 - 0.80 * down), gleam); e *= 1.0 - 0.35 * gleam;
	if (k == 7 && lake) shine *= 1.0 - 0.65 * down * (1.0 - gleam);          // below eye level it has the ground in it
	if (shine > 0.004) e += sky_with(normalize(r + vec3(0.0, 0.02, 0.0)), 2.0, 0.0) * (k == 7 ? mix(vec3(1.0), c * mix(2.4, 3.6, gleam), mix(0.7, 0.95, gleam)) : vec3(1.0)) * shine * (1.0 - 0.30 * puddle) * smoothstep(0.05, 0.55, sk) * (1.0 - puddle * street(wp));          // poolsky.gdshader lays the sky on the pools, wherever nothing is mirrored in front of it
	if (k == 7 && !lake) {                              // bare metal in the hand shows you the sky more than itself
		vec3 hue = c / max(max(c.r, max(c.g, c.b)), 0.02);
		e = e * 0.50 + sky_with(normalize(r + vec3(0.0, 0.02, 0.0)), 2.0, 0.0) * hue * (0.05 + 0.80 * max(c.r, max(c.g, c.b))) * (0.42 + 0.55 * fr) * smoothstep(0.03, 0.5, sk) * (0.65 + 0.5 * fine.b);
	}
	if (k == 6) e += c * g_bounce * pow(clamp(dot(-v, g_sun), 0.0, 1.0), 3.0) * 1.6 * sk;    // light through leaves
	if (k == 8) e = c * g_lamp * 5.0;
	o.emit = e;
	return o;
}

Paint paint(vec3 wp, vec3 n, vec3 eye, vec4 col, vec2 baked, vec2 kind, bool lake) { return paint_at(wp, n, wp, n, eye, col, baked, kind, lake); }

float caustic(vec3 wp, float px) {          // px: how much of the bed one pixel takes in
	vec2 p = wp.xz * 0.23 + wp.y * 0.05;
	float a = texture(g_noise, p + TIME * 0.02).g, b = texture(g_noise, p * 1.13 - TIME * 0.017).g;
	return mix(pow(max(1.0 - abs(a - b) * 2.0, 0.0), 14.0), 0.16, smoothstep(0.010, 0.045, px));          // threads too thin to draw are only light
}

// rgb and how much of it lies between the eye and the point: lake water, then air
vec3 indoors(vec3 wp, vec3 eye, float sky) { float L = distance(wp, eye); return wp.y < g_water ? wp : eye + (wp - eye) * (1.0 - min(9.0 / L, 1.0) * smoothstep(0.16, 0.05, sky)); }          // no mist in a room: what sees next to nothing of the sky counts as that much nearer
vec4 air(vec3 wp, vec3 eye) {
	vec3 d = wp - eye; float L = length(d); d /= L;
	float w = 0.0; vec3 wc = g_deep;
	if (in_boat(wp)) w = 0.0;
	else if (wp.y < g_water && eye.y > g_water) { w = 1.0 - exp(-L * (g_water - wp.y) / max(eye.y - wp.y, 0.01) * 0.105); }
	else if (eye.y <= g_water) w = 1.0 - exp(-L * 0.12);
	float low = exp(-max(min(wp.y, eye.y) + 25.5, 0.0) * 0.10);
	if (eye.y <= g_water) return vec4(wc * g_out, w);
	float La = wp.y < g_water && eye.y > g_water && !in_boat(wp) ? L * (eye.y - g_water) / max(eye.y - wp.y, 0.01) : L;       // there's no mist under water
	float lid = max(g_water, -25.5), h0 = max(eye.y - lid, 0.0) * 0.05, h1 = max(wp.y - lid, 0.0) * 0.05, dh = h1 - h0;       // mist lies on the water and thins upwards: all there is of it along the way
	float fog = 0.022 * max(La - 6.0, 0.0) * (abs(dh) < 0.01 ? exp(-h0) : (exp(-h0) - exp(-h1)) / dh);
	float f = 1.0 - exp(-max(La - 6.0, 0.0) * (0.0006 + 0.0042 * g_mist * low) - g_haze * fog);
	vec3 fc = sky_base(normalize(vec3(d.x, max(d.y, 0.03), d.z)));
	fc = mix(fc, g_amb, 0.25);
	float t = 1.0 - (1.0 - w) * (1.0 - f);
	return vec4((wc * w * (1.0 - f) + fc * f) / max(t, 1e-4) * g_out, t);
}

// The lake's face: how it heaves, and what it gives back of the sky. One for the lake itself and for the gaps in what is mirrored in it, or the gaps would show.
vec2 lake_swell(vec3 wp, float L) {
	vec2 at = wp.xz - vec2(0.6, 0.0) * TIME * smoothstep(-24.0, -26.5, g_water);          // when it is only a river again, it runs, and to the dam
	vec2 a = texture(g_noise, at * 0.021 + TIME * vec2(0.004, 0.002)).rg + texture(g_noise, at * 0.083 - TIME * vec2(0.007, 0.010)).gb - 1.0;
	a += (texture(g_noise, at * 0.41 + TIME * vec2(0.02, -0.013)).rg - 0.5) * 0.9 * exp(-L * 0.03);
	return a;
}
vec4 lake_face(vec3 wp, vec3 v, float L) {
	vec2 a = lake_swell(wp, L);
	float calm = texture(g_noise, wp.xz * 0.0035 + 0.2).r;
	vec3 n = normalize(vec3(a.x, 1.0 / (0.35 * mix(0.05, 0.20, smoothstep(0.35, 0.8, calm)) / (1.0 + L * 0.004)), a.y));
	float nv = clamp(abs(dot(n, v)), 0.0, 1.0);
	float f = 0.03 + 0.97 * pow(1.0 - nv, 4.2);
	vec3 r = reflect(-v, n); r.y = abs(r.y);
	vec3 c = sky_color(r, 1.0);
	c += g_glow * pow(max(dot(r, g_sun), 0.0), 420.0) * 5.0;
	vec4 fg = air(wp + vec3(0.0, 0.01, 0.0), wp + v * L);
	return vec4(mix(c * g_out, fg.rgb, fg.a), clamp(f + 0.05, 0.0, 1.0));
}
