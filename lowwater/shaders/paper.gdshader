shader_type spatial;
// A letter. Lit like held.gdshader, with the ink read by where it lies on the sheet, so that nothing the paper does can part them.
render_mode ambient_light_disabled, specular_schlick_ggx, cull_back;
#include "paint.gdshaderinc"
uniform sampler3D probe : filter_linear, repeat_disable;
uniform vec3 probe_lo; uniform vec3 probe_size;
uniform vec4 room[7]; uniform vec3 room_y[7]; uniform vec4 room_at[7];
uniform sampler2D ink : filter_linear_mipmap_anisotropic, repeat_disable, hint_default_black;
uniform vec3 ink_colour : source_color = vec3(0.1); uniform vec3 spilt : source_color = vec3(1.0); uniform float lead = 0.0;             // pencil shines a little
instance uniform vec4 glow : source_color = vec4(0.0);
instance uniform float inside = 0.0;
instance uniform vec4 bend = vec4(0.0);                     // where fingers hold it, and how it curves away from there: across, along
varying vec3 wp; varying vec3 wn; varying vec3 light; varying vec3 op; varying vec3 on; varying vec2 tilt;
void vertex() {
	op = VERTEX; on = NORMAL; vec2 d = VERTEX.xy - bend.xy; VERTEX.z -= dot(bend.zw, d * d); NORMAL = normalize(NORMAL + vec3(2.0 * bend.zw * d, 0.0) * NORMAL.z);
	tilt = clamp(NORMAL.xy * sign(NORMAL.z), -0.6, 0.6); wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz); vec3 at = wp + wn * 0.1;
	for (int i = 0; i < 7; i++) {
		if (wp.y < room_y[i].x || wp.y > room_y[i].y) continue;
		vec2 e = room[i].zw - abs(wp.xz - room[i].xy); float k = smoothstep(-0.35, 0.0, min(e.x, e.y));
		at.xz = mix(at.xz, clamp(at.xz, room_at[i].xy, room_at[i].zw), k); at.y = mix(at.y, max(at.y, room_y[i].z), k);
	}
	light = textureLod(probe, clamp(((at - probe_lo) / probe_size).xzy, 0.004, 0.996), 0.0).rgb; light *= light;
	if (wp.y > -9.0 && wp.z > -80.0) light = mix(light, vec3(1.0, 0.1, 0.0), smoothstep(-9.0, -5.0, wp.y));
}
void fragment() {
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz, n = normalize(wn), m = normalize(on);
	vec2 on_it = texture(ink, vec2(0.5 + op.x / 0.15, 0.5 - op.y / 0.21)).rg; float wet = m.z > 0.0 ? 1.0 - pow(1.0 - on_it.r, 1.6) : on_it.r * 0.09;          // and on the back, a ghost of it
	vec4 rag = texture(g_noise, op.xy * vec2(9.0, 31.0)); float crease = min(abs(op.y - 0.035), abs(op.y + 0.035)) + (rag.r - 0.5) * 0.0005, worn = smoothstep(0.0005 + fwidth(op.y), 0.0, crease) * smoothstep(0.30, 0.62, rag.g);
	vec3 tint = mix(vec3(1.0), ink_colour, wet) * mix(vec3(1.0), spilt, on_it.g * (m.z > 0.0 ? 1.0 : 0.6)); tint = mix(tint, tint * 0.80 + 0.08, worn) * (1.0 - 0.10 * smoothstep(0.004, 0.0, crease));             // where it was folded the face of it has cracked
	vec4 c = COLOR; c.a = sqrt(clamp(light.b * (0.5 + 0.5 * n.y), 0.0, 1.0)) * 0.5 * UV.x; c.rgb *= sqrt(tint * (1.0 + dot(tilt, vec2(0.45, 0.9))));             // folds show by how each third takes the light
	Paint p = paint_at(wp, n, op * 11.0, m, eye, c, vec2(UV.x * max(light.r, inside * 0.3 / max(g_eyes * g_eyes, 1.0)), UV.y * light.r + UV.x * light.g), UV2, false);
	ALBEDO = p.albedo; ROUGHNESS = mix(p.rough, 0.45, wet * lead); SPECULAR = 0.4; NORMAL = normalize((VIEW_MATRIX * vec4(facing(p.normal, normalize(eye - wp)), 0.0)).xyz);
	EMISSION = p.emit + glow.rgb * glow.a * min(COLOR.rgb * COLOR.rgb * tint * 1.25, 1.0); EMISSION *= seen(EMISSION, smoothstep(0.10, 0.42, light.r) * (1.0 - inside)); FOG = air(wp, eye);
}
