shader_type sky;
#include "sky.gdshaderinc"
global uniform float g_water; global uniform vec3 g_deep;
void sky() { COLOR = (POSITION.y < g_water ? g_deep : sky_color(EYEDIR, 0.0)) * g_eyes; }
