shader_type spatial;
render_mode unshaded, depth_test_disabled, depth_draw_never, blend_mix, cull_back, fog_disabled;
uniform float dark = 0.0; uniform float edge = 0.0; uniform float lens = 0.0;
varying vec3 dir;
void vertex() { dir = (MODELVIEW_MATRIX * vec4(VERTEX, 1.0)).xyz - EYE_OFFSET; }          // from each eye, or one has more of it than the other and it hangs in front of you
void fragment() {
	float r = 1.0 - normalize(dir).z * -1.0;                       // 0 straight ahead, 1 at the sides
	float e = smoothstep(0.02, 0.55, r) * edge;
	float l = smoothstep(0.10, 0.72, r) * lens * 0.86;          // it closes in from the sides, and leaves you what's lit
	float a = max(dark, max(e, l));
	ALBEDO = mix(vec3(0.0), vec3(0.085, 0.008, 0.006), step(max(dark, e), l) * (1.0 - dark)); ALPHA = a;
	if (a < 0.003) discard;
}
