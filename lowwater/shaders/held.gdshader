shader_type spatial;
// Things that move. Their light comes from a volume baked over the town.
render_mode ambient_light_disabled, specular_schlick_ggx, cull_back;
#include "paint.gdshaderinc"
uniform sampler3D probe : filter_linear, repeat_disable;
uniform vec3 probe_lo; uniform vec3 probe_size;
uniform vec4 room[7]; uniform vec3 room_y[7];               // middle and half size of each room; floor, ceiling and the first point above the floor
uniform vec4 room_at[7];                                    // the first and last points of the volume that are inside it, across and along
uniform bool two_sided = false;
instance uniform vec4 glow : source_color = vec4(0.0);      // added light: a = how much
instance uniform float inside = 0.0;                        // 1 in the hand: never quite dark
instance uniform vec2 lay = vec2(0.0, 1.0);                 // a rope: at which turn it starts, and how much it is stretched
instance uniform vec2 bend = vec2(0.0);                    // a wing: how far the hand of it droops, and how far it is swept back
varying vec3 wp; varying vec3 wn; varying vec3 light; varying vec3 op; varying vec3 on;
instance uniform float close = 1.0;                         // 1: fine grain, for what you hold; less for big things
void vertex() {
	op = VERTEX; on = NORMAL;
	if (bend != vec2(0.0)) {
		float s = smoothstep(0.12, 0.40, VERTEX.x); vec2 c = cos(bend * s), d = sin(bend * s); vec3 p = VERTEX - vec3(0.24, 0.03, 0.0) * step(0.001, s), n = NORMAL;
		p = vec3(p.x * c.x + p.y * d.x, p.y * c.x - p.x * d.x, p.z); n = vec3(n.x * c.x + n.y * d.x, n.y * c.x - n.x * d.x, n.z);
		p = vec3(p.x * c.y - p.z * d.y, p.y, p.z * c.y + p.x * d.y); n = vec3(n.x * c.y - n.z * d.y, n.y, n.z * c.y + n.x * d.y);
		VERTEX = p + vec3(0.24, 0.03, 0.0) * step(0.001, s); NORMAL = n;
	}
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 at = wp + wn * 0.1; float indoors = 0.0;
	for (int i = 0; i < 7; i++) {                           // the volume is coarser than a wall is thick: indoors, ask only the points that are indoors too
		if (wp.y < room_y[i].x || wp.y > room_y[i].y) continue;
		vec2 d = room[i].zw - abs(wp.xz - room[i].xy); float k = smoothstep(-0.35, 0.0, min(d.x, d.y)); indoors = max(indoors, k);
		at.xz = mix(at.xz, clamp(at.xz, room_at[i].xy, room_at[i].zw), k); at.y = mix(at.y, max(at.y, room_y[i].z), k);
	}
	vec3 q = (at - probe_lo) / probe_size;
	light = textureLod(probe, clamp(q.xzy, 0.004, 0.996), 0.0).rgb; light *= light;
	if (wp.y > -9.0 && wp.z > -80.0) light = mix(light, vec3(1.0, 0.1, 0.0), smoothstep(-9.0, -5.0, wp.y) * (1.0 - indoors));          // but not on the stairs of the tower, nor in a loft
}
void fragment() {
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz;
	vec3 n = normalize(wn);                                 // no flipping: the left hand is the right one mirrored, and says it faces away
	vec4 c = COLOR; c.a = sqrt(clamp(light.b * (0.5 + 0.5 * n.y), 0.0, 1.0)) * 0.5 * UV.x;
	vec3 grit = op * mix(1.0, 11.0, close); vec3 m = normalize(on);
	int k = int(UV2.x + 0.5);
	float knit = 0.0;
	if (k == 11 && UV2.y > 0.5) {                            // a jersey: UV2.y counts the ribs round it, and the wool lies in a V on each
		float r = (UV2.y - 1.0) * 88.0, w = 1.0 - smoothstep(0.10, 0.36, fwidth(r)), x = fract(r) - 0.5, row = op.z * 290.0 - abs(x) * 1.6, up = 1.0 - smoothstep(0.12, 0.42, fwidth(op.z * 290.0));
		vec3 about = normalize(mat3(MODEL_MATRIX) * cross(vec3(0.0, 0.0, 1.0), m) + 1e-5), along = normalize(mat3(MODEL_MATRIX) * vec3(0.0, 0.0, 1.0));
		n = normalize(n + about * sin(x * 6.2832) * 0.21 * w + along * cos(row * 6.2832) * 0.08 * up * w); knit = w * (0.5 - 0.5 * cos(x * 6.2832) + 0.22 * up * sin(row * 6.2832));          // pale on the rib, dark between
	} else if (close > 0.5 && k == 11) { vec4 a = tri(g_noise, op * 24.0, m); n = normalize(n + (a.rgb - a.gbr) * 0.34); }            // leather and cloth have a tooth
	Paint p = paint_at(wp, n, grit, m, eye, c, vec2(UV.x * max(light.r, inside * 0.3 / max(g_eyes * g_eyes, 1.0)), UV.y * light.r + UV.x * light.g), k == 15 ? vec2(UV2.x, lay.x + UV2.y * lay.y) : knit != 0.0 ? vec2(11.0, 0.0) : UV2, false);
	ALBEDO = p.albedo * (1.0 - 0.26 * knit); float far = smoothstep(7.0, 32.0, distance(eye, wp));      // struts a pixel wide would only twinkle
	ROUGHNESS = mix(settle(p.rough, p.normal), 0.9, far); SPECULAR = mix(0.4, 0.12, far); METALLIC = k == 7 ? 0.75 * close : 0.0;
	NORMAL = normalize((VIEW_MATRIX * vec4(facing(p.normal, normalize(eye - wp)), 0.0)).xyz);
	bool lamp = k == 8 || k == 9;                            // a lamp shines; anything else is only lifted, in its own colour, and no more in a dark room than out of doors
	EMISSION = p.emit * seen(p.emit, smoothstep(0.10, 0.42, light.r) * (1.0 - inside)) + (lamp ? glow.rgb * glow.a : vec3(0.0)) * mix(g_eyes, g_out, smoothstep(0.10, 0.42, light.r) * (1.0 - inside));
	if (!lamp) EMISSION += glow.rgb * glow.a * min(p.albedo * 2.6 + 0.04, vec3(1.0)); FOG = air(wp, eye);
}
