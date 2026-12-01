extends SceneTree
## I/O microbenchmark, not a MovieWriter replacement. RGB8 roundtrip is exact.
func _initialize() -> void:
	var source := Image.new()
	if source.load("res://capture-source.png")!=OK:
		push_error("Source PNG missing")
		quit(1)
		return
	source.convert(Image.FORMAT_RGBA8)
	var original := source.get_data()
	var png_times: Array[float]=[]
	var raw_times: Array[float]=[]
	for i in range(3):
		var start := Time.get_ticks_usec()
		if source.save_png("res://bench.png")!=OK:
			quit(1)
			return
		png_times.append(float(Time.get_ticks_usec()-start)/1000.0)
		start=Time.get_ticks_usec()
		var output := FileAccess.open("res://bench.rgba",FileAccess.WRITE)
		if output==null:
			quit(1)
			return
		output.store_buffer(original)
		output.flush()
		output.close()
		raw_times.append(float(Time.get_ticks_usec()-start)/1000.0)
		var check := Image.new()
		if check.load("res://bench.png")!=OK:
			quit(1)
			return
		check.convert(Image.FORMAT_RGBA8)
		var raw := FileAccess.get_file_as_bytes("res://bench.rgba")
		if check.get_data()!=original or raw!=original:
			push_error("Lossless capture roundtrip failed")
			quit(1)
			return
	print("NATIVE_CAPTURE_IO ",JSON.stringify({"resolution":[source.get_width(),source.get_height()],"rgba_bytes":original.size(),"png_ms":png_times,"raw_ms":raw_times,"pixel_exact":true,"scope":"image-write-only; excludes GPU readback and MovieWriter timing"}))
	quit(0)
