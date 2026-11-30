extends Node2D
## Geographical context illustration: reviewed static locations, not tactical routes.
@export var map_texture: Texture2D
@export var labels: PackedStringArray
@export var normalized_points: PackedVector2Array
@export var frame := Rect2(160, 120, 1600, 840)
@export var heading := "Geographical context — illustrative"
func _ready() -> void:
	queue_redraw()
func _draw() -> void:
	if map_texture == null or labels.size() != normalized_points.size():
		return
	draw_texture_rect(map_texture, frame, false)
	var font := ThemeDB.fallback_font
	for i in range(labels.size()):
		var p := frame.position + normalized_points[i] * frame.size
		draw_circle(p, 7, Color(0.92, 0.77, 0.45))
		draw_string_outline(font, p + Vector2(12, -10), labels[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 28, 5, Color.BLACK)
		draw_string(font, p + Vector2(12, -10), labels[i], HORIZONTAL_ALIGNMENT_LEFT, -1, 28, Color.WHITE)
	draw_string(font, frame.position + Vector2(0, -20), heading, HORIZONTAL_ALIGNMENT_LEFT, -1, 38, Color.WHITE)
