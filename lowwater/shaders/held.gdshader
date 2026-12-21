shader_type spatial;
// Things that move. Their light comes from a volume baked over the town.
render_mode ambient_light_disabled, specular_schlick_ggx, cull_back;
#include "paint.gdshaderinc"
uniform sampler3D probe : filter_linear, repeat_disable;
uniform vec3 probe_lo; uniform vec3 probe_size;
uniform bool two_sided = false;
instance uniform vec4 glow : source_color = vec4(0.0);      // added light: a = how much
instance uniform float inside = 0.0;                        // 1 in the hand: never quite dark
varying vec3 wp; varying vec3 wn; varying vec3 light;
void vertex() {
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz);
	vec3 q = (wp + wn * 0.1 - probe_lo) / probe_size;
	light = textureLod(probe, clamp(q.xzy, 0.004, 0.996), 0.0).rgb; light *= light;
	if (wp.y > -9.0 && wp.z > -80.0) light = mix(light, vec3(1.0, 0.1, 0.0), smoothstep(-9.0, -5.0, wp.y));
}
void fragment() {
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz;
	vec3 n = normalize(wn); if (!FRONT_FACING) n = -n;
	vec4 c = COLOR; c.a = sqrt(clamp(light.b * (0.5 + 0.5 * n.y), 0.0, 1.0)) * 0.5 * UV.x;
	Paint p = paint(wp, n, eye, c, vec2(UV.x * max(light.r, inside * 0.3), UV.y * light.r + UV.x * light.g), UV2, false);
	ALBEDO = p.albedo; ROUGHNESS = p.rough; SPECULAR = 0.4;
	NORMAL = normalize((VIEW_MATRIX * vec4(p.normal, 0.0)).xyz);
	EMISSION = p.emit + glow.rgb * glow.a;
	FOG = air(wp, eye);
}
