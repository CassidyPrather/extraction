shader_type spatial;
// The dark round the foot of whatever stands on a table or a shelf, laid over the wood like a film. tools/sits.py worked it out.
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, fog_disabled, cull_disabled;
uniform sampler2D taken : repeat_disable, filter_linear_mipmap;
varying float near;
void vertex() { near = smoothstep(11.0, 7.0, distance((MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz, CAMERA_POSITION_WORLD)); }
void fragment() { ALBEDO = vec3(0.004, 0.004, 0.007); ALPHA = near * 0.80 * (1.0 - exp(-5.5 * max(texture(taken, UV).r - 0.015, 0.0))); }
