shader_type spatial;
render_mode unshaded, cull_disabled, depth_draw_never;
#include "paint.gdshaderinc"
varying vec3 wp;
void vertex() {          // it keeps seven centimetres from your eyes, up or down, or the piece right in front of them would be cut away
	wp = (MODEL_MATRIX * vec4(VERTEX, 1.0)).xyz; float up = INV_VIEW_MATRIX[3].y - wp.y;
	float off = max(0.07 - abs(up), 0.0) * (up < 0.0 ? 1.0 : -1.0); wp.y += off; VERTEX.y += off;
}
void fragment() {
	if (in_boat(wp + vec3(0.0, 0.02, 0.0))) discard;
	vec3 eye = (INV_VIEW_MATRIX * vec4(EYE_OFFSET, 1.0)).xyz;
	vec3 v = eye - wp; float L = length(v); v /= L;
	vec4 face = lake_face(wp, v, L); ALBEDO = face.rgb; ALPHA = face.a;
	if (!FRONT_FACING) { float k = exp(-L * 0.10); vec2 a = lake_swell(wp, L); ALBEDO = g_deep * (1.0 + 3.0 * k * (0.6 + a.x)) * g_out; ALPHA = 1.0 - 0.45 * k; }
	FOG = vec4(0.0);
}
