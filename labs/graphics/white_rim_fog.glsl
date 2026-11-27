// Isolated GLSL example for C09.05. Set uniforms in a teaching harness.
#version 150
uniform vec3 surface_linear;
uniform vec3 haze_linear;
uniform float density;
in float view_distance;
out vec4 fragment_color;

void main() {
    float transmission = exp(-max(density, 0.0) * max(view_distance, 0.0));
    fragment_color = vec4(mix(haze_linear, surface_linear, transmission), 1.0);
}
