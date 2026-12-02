shader_type canvas_item;
// Бумага: неровный тон листа, волокна и пятнышки поверх цвета подложки.
// Координаты — локальные, поэтому фактура не «плывёт» при прокрутке.

uniform float amount : hint_range(0.0, 0.3) = 0.09;
varying vec2 local;

float hash(vec2 p) {
	return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453);
}

float noise(vec2 p) {
	vec2 i = floor(p);
	vec2 f = fract(p);
	f = f * f * (3.0 - 2.0 * f);
	return mix(mix(hash(i), hash(i + vec2(1.0, 0.0)), f.x), mix(hash(i + vec2(0.0, 1.0)), hash(i + vec2(1.0, 1.0)), f.x), f.y);
}

void vertex() {
	local = VERTEX;
}

void fragment() {
	float blot = noise(local / 140.0) * 0.55 + noise(local / 40.0) * 0.3;
	float fiber = noise(local * vec2(0.9, 0.08)) * 0.5 + hash(floor(local)) * 0.5;
	float speck = step(0.997, hash(floor(local / 2.0) + 17.0));
	float k = 1.0 - amount + amount * (blot * 0.8 + fiber * 0.35) - speck * 0.12;
	COLOR.rgb *= k;
}
