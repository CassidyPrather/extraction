shader_type sky;
#include "sky.gdshaderinc"
void sky() { COLOR = sky_color(EYEDIR, 0.0) * g_eyes; }
