shader_type canvas_item;
render_mode blend_mul;
// Свет настольной лампы поверх кабинета: тёплое пятно под лампой, холодный полумрак по краям.
// Умножает то, что уже нарисовано (экран не перечитывает — работает в Compatibility и вебе).

uniform vec2 center = vec2(0.63, 0.64);
uniform vec2 radius = vec2(0.5, 0.62);
uniform float ambient : hint_range(0.0, 1.0) = 0.62;
uniform vec3 warm = vec3(1.04, 0.97, 0.86);
uniform vec3 cool = vec3(0.82, 0.86, 0.95);

void fragment() {
	float l = 1.0 - smoothstep(0.0, 1.0, length((UV - center) / radius));
	vec3 c = mix(cool * ambient, warm, l * l * (3.0 - 2.0 * l));
	float v = smoothstep(0.42, 0.85, length((UV - vec2(0.5)) * vec2(1.0, 1.25)));
	COLOR = vec4(c * (1.0 - v * 0.3), 1.0);
}
