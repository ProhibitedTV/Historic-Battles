extends Node3D
## Exact piecewise-triangular interpolation of a native-stride survey mesh.
@export var metadata_path: String
@export var grid_path: String
var rows: int
var cols: int
var x0: float
var z0: float
var elevation_origin: float
var heights := PackedFloat32Array()

func load_surface() -> bool:
	var parsed: Variant = JSON.parse_string(FileAccess.get_file_as_string(metadata_path))
	if not parsed is Dictionary or int(parsed.get("mesh_stride_m",0)) != 1:
		return false
	var record: Dictionary = parsed["height_grid"]
	rows = int(record["rows"])
	cols = int(record["cols"])
	var origin: Array = parsed["origin_easting_northing_height"]
	x0 = float(record["sample_center_easting"]) - float(origin[0])
	z0 = float(origin[1]) - float(record["sample_center_northing"])
	elevation_origin = float(origin[2])
	var bytes := FileAccess.get_file_as_bytes(grid_path)
	if rows < 2 or cols < 2 or bytes.size() != rows * cols * 4:
		return false
	heights = bytes.to_float32_array()
	return heights.size() == rows * cols

func elevation_at(x: float, z: float) -> float:
	var u := x - x0
	var v := z - z0
	if u < 0.0 or v < 0.0 or u > cols - 1 or v > rows - 1 or heights.is_empty():
		return NAN
	var c := mini(floori(u),cols-2)
	var r := mini(floori(v),rows-2)
	var a := u-c
	var b := v-r
	var h00: float = heights[r*cols+c]
	var h10: float = heights[r*cols+c+1]
	var h01: float = heights[(r+1)*cols+c]
	var h11: float = heights[(r+1)*cols+c+1]
	if a+b <= 1.0:
		return h00+(h10-h00)*a+(h01-h00)*b-elevation_origin
	return h11+(h01-h11)*(1.0-a)+(h10-h11)*(1.0-b)-elevation_origin

func slope_at(x: float,z: float) -> float:
	var dx := (elevation_at(x+0.5,z)-elevation_at(x-0.5,z))
	var dz := (elevation_at(x,z+0.5)-elevation_at(x,z-0.5))
	return rad_to_deg(atan(sqrt(dx*dx+dz*dz)))

# Exact normal of the triangle used by elevation_at; no smoothing across a ridge.
func normal_at(x: float,z: float) -> Vector3:
	var u := x-x0
	var v := z-z0
	if u<0.0 or v<0.0 or u>cols-1 or v>rows-1 or heights.is_empty():
		return Vector3.ZERO
	var c := mini(floori(u),cols-2)
	var r := mini(floori(v),rows-2)
	var h00: float = heights[r*cols+c]
	var h10: float = heights[r*cols+c+1]
	var h01: float = heights[(r+1)*cols+c]
	var h11: float = heights[(r+1)*cols+c+1]
	if u-c+v-r<=1.0:
		return Vector3(h00-h10,1.0,h00-h01).normalized()
	return Vector3(h01-h11,1.0,h10-h11).normalized()
