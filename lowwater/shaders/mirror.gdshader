shader_type spatial;
// What is mirrored, painted. Each pixel once: leaves half a kilometre off share one
// step of the depth buffer, and two or three of them shining through each other make
// white specks in the mist.
render_mode unshaded, cull_disabled, depth_draw_always;
stencil_mode read, write, compare_not_equal, 1;
#include "mirror.gdshaderinc"
