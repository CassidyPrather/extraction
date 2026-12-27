shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
#include "paint.gdshaderinc"
uniform float rough = 0.35;
varying vec3 wp;
void vertex() {          // it keeps seven centimetres from your eyes, up or down, or the piece right in front of them would be cut away
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; float up = INV_VIEW_MATRIX[3].y - wp.y;
	float off = max(0.07 - abs(up), 0.0) * (up < 0.0 ? 1.0 : -1.0); wp.y += off; VERTEX.y += off;
}
void fragment() {
	if (in_boat(wp + vec3(0.0, 0.02, 0.0))) discard;
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz;
	vec3 v = eye - wp; float L = length(v); v /= L;
	vec2 at = wp.xz - vec2(0.6, 0.0) * TIME * smoothstep(-24.0, -26.5, g_water);          // when it is only a river again, it runs, and to the dam
	vec2 a = texture(g_noise, at * 0.021 + TIME * vec2(0.004, 0.002)).rg + texture(g_noise, at * 0.083 - TIME * vec2(0.007, 0.010)).gb - 1.0;
	a += (texture(g_noise, at * 0.41 + TIME * vec2(0.02, -0.013)).rg - 0.5) * 0.9 * exp(-L * 0.03);
	float calm = texture(g_noise, wp.xz * 0.0035 + 0.2).r;
	vec3 n = normalize(vec3(a.x, 1.0 / (rough * mix(0.05, 0.20, smoothstep(0.35, 0.8, calm)) / (1.0 + L * 0.004)), a.y));
	float nv = clamp(abs(dot(n, v)), 0.0, 1.0);
	float f = 0.03 + 0.97 * pow(1.0 - nv, 4.2);
	vec3 r = reflect(-v, n); r.y = abs(r.y);
	vec3 c = sky_color(r, 1.0);
	c += g_glow * pow(max(dot(r, g_sun), 0.0), 420.0) * 5.0;
	vec4 fg = air(wp + vec3(0.0, 0.01, 0.0), eye);
	ALBEDO = mix(c * g_out, fg.rgb, fg.a); ALPHA = clamp(f + 0.05, 0.0, 1.0);
	if (!FRONT_FACING) { float k = exp(-L * 0.10); ALBEDO = g_deep * (1.0 + 3.0 * k * (0.6 + a.x)) * g_out; ALPHA = 1.0 - 0.45 * k; }
	FOG = vec4(0.0);
}
