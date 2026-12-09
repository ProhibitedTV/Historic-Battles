extends SceneTree
const Fidelity=preload("res://character_fidelity.gd")
func _initialize() -> void:
	call_deferred("run")
func require(v: bool, reason: String) -> bool:
	if not v:
		push_error(reason)
		quit(1)
	return v
func run() -> void:
	var cam:=Camera3D.new()
	root.add_child(cam)
	cam.current=true
	cam.fov=45
	cam.near=.1
	cam.far=500
	await process_frame
	var output:=Vector2i(3840,2160)
	var near:=Fidelity.projected(cam,AABB(Vector3(-.3,-.85,-3.3),Vector3(.6,1.7,.6)),output)
	var mid:=Fidelity.projected(cam,AABB(Vector3(-.3,-.85,-20.3),Vector3(.6,1.7,.6)),output)
	var far:=Fidelity.projected(cam,AABB(Vector3(-.3,-.85,-100.3),Vector3(.6,1.7,.6)),output)
	var off:=Fidelity.projected(cam,AABB(Vector3(900,-.85,-10),Vector3(.6,1.7,.6)),output)
	if not require(near.valid and mid.valid and far.valid and off.valid,"projection invalid"):return
	if not require(near.visible and mid.visible and far.visible and not off.visible,"frustum visibility wrong"):return
	if not require(Fidelity.tier(near.pixels,true)=="full" and Fidelity.tier(mid.pixels,true)=="skinned" and Fidelity.tier(far.pixels,true)=="vat","tier threshold wrong"):return
	var rows: Array=[
		{"id":"a","peak_px":near.pixels,"visible":true,"indirect_visible":false,"hero":false},
		{"id":"b","peak_px":mid.pixels,"visible":true,"indirect_visible":false,"hero":false},
		{"id":"c","peak_px":far.pixels,"visible":true,"indirect_visible":false,"hero":false},
		{"id":"d","peak_px":0,"visible":false,"indirect_visible":true,"indirect_tier":"skinned","hero":false},
		{"id":"e","peak_px":0,"visible":false,"indirect_visible":false,"hero":false}]
	var result:=Fidelity.allocate(rows,{"full":1,"skinned":2,"vat":1})
	if not require(result.valid and result.within_budget and result.counts=={"full":1,"skinned":2,"vat":1,"offscreen":1},"allocation mismatch"):return
	var over:=Fidelity.allocate(rows,{"full":0,"skinned":2,"vat":1})
	if not require(over.valid and not over.within_budget and over.assignments.a=="full","silent quality downgrade"):return
	print("NATIVE_CHARACTER_FIDELITY ",JSON.stringify({"projected_pixels":[near.pixels,mid.pixels,far.pixels],"counts":result.counts,"over_budget":over.over_budget}))
	cam.queue_free()
	await process_frame
	quit(0)
