shader_type canvas_item;
// Вспышка при попадании: смешивает цвет спрайта с flash_color.
// Оттенок (липкая слизь Липуна и т.п.): перекрашивает спрайт в tint_color с сохранением светотени.
uniform float flash : hint_range(0.0, 1.0) = 0.0;
uniform vec4 flash_color : source_color = vec4(1.0, 1.0, 1.0, 1.0);
uniform float tint : hint_range(0.0, 1.0) = 0.0;
uniform vec4 tint_color : source_color = vec4(0.45, 0.95, 0.3, 1.0);

void fragment() {
	vec4 c = texture(TEXTURE, UV) * COLOR;
	float lum = dot(c.rgb, vec3(0.3, 0.55, 0.15));
	vec3 tinted = tint_color.rgb * (0.35 + lum * 1.25);
	vec3 rgb = mix(c.rgb, tinted, tint);
	COLOR = vec4(mix(rgb, flash_color.rgb, flash), c.a);
}
