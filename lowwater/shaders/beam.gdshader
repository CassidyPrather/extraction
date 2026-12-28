shader_type spatial;
// Lamplight hanging in damp air: a cone that thins with distance and at its edge. It starts clear of the beak, or it would hang a veil over the bird.
render_mode unshaded, blend_add, cull_disabled, depth_draw_never, shadows_disabled, fog_disabled;
global uniform sampler2D g_noise : repeat_enable, filter_linear_mipmap; global uniform float g_out; global uniform float g_haze;
uniform float floor_y = 0.0; uniform float far[8]; uniform vec3 tint = vec3(0.3, 0.2, 0.1);
varying vec3 wp; varying float k; varying vec3 wn; varying float stop;
void vertex() { wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; wn = normalize((MODEL_MATRIX * vec4(NORMAL, 0.0)).xyz); k = 0.5 - VERTEX.y / 24.0;
	float a = fract(atan(VERTEX.z, VERTEX.x) / 6.28318) * 8.0; int i = int(a) % 8; stop = min(far[i], far[(i + 1) % 8]); }
void fragment() {
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz; vec3 v = normalize(eye - wp);
	float rim = pow(abs(dot(normalize(wn), v)), 1.6);
	float n = texture(g_noise, wp.xz * 0.05 + vec2(TIME * 0.01, wp.y * 0.06)).r;
	float near = smoothstep(0.2, 2.5, distance(eye, wp));
	ALBEDO = tint * (1.0 + 1.3 * g_haze) * g_out * rim * smoothstep(0.07, 0.24, k) * pow(1.0 - k, 1.6) * vec3(1.0, 0.90, 0.72) * (0.55 + 0.9 * n) * near * smoothstep(0.0, 3.0, wp.y - floor_y) * smoothstep(stop + 0.4, stop - 1.2, k * 24.0); ALPHA = 1.0;
}
