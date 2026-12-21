shader_type spatial;
render_mode unshaded, blend_mix, depth_draw_never, shadows_disabled, fog_disabled;
void fragment() { ALBEDO = vec3(0.004, 0.005, 0.01); ALPHA = 0.72 * pow(max(1.0 - length(UV - 0.5) * 2.0, 0.0), 1.7); }
