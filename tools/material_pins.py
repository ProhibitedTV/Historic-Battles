"""Byte-exact photographic material pins from native CI run 46559112153."""
PINS={
    "Ground053": {
        "archive_sha256": "baf0f07f9b5938d407097b8250d80938f65342ffd4ee79718392f54a779fef3b",
        "dimensions": [
            1024,
            1024
        ],
        "files": {
            "basecolor.png": "902b392e9d5fa107301e8816c1b167d483bf4eb9795a25acaab949d90855548a",
            "normal.png": "0e9d873734b169dad18052f524146ef6fd8b60cf8477e2aee89d0ba8b8653892",
            "roughness.png": "7e3186af080191299c713a2b67db28082220c3857a280a41d5f886e72b32a8d7",
            "height.png": "f05482f6ac300a7ba815cad6736f5da0aea1601666d57197cd3f4e1de0377b86"
        }
    },
    "Bark001": {
        "archive_sha256": "c585486ef1c00a383cd603340b19bcceab429246a10857ad41c8424f0a8b8515",
        "dimensions": [
            512,
            1024
        ],
        "files": {
            "basecolor.png": "404f477feb24501f00dc145ccb285ecf4a439fbc3430c69e9376237b43d617e3",
            "normal.png": "4361d37eca4d91d5cf6ac996f6e8628f2269613be988b21270bce28f854284cc",
            "roughness.png": "2b58947e3feefac660c50ced29e325991ed271396105758d80231b5a989ef8ed",
            "height.png": "2f434e437e85febda5d427f8f5d18660dd7ae48aaed63a514aa700212f6c8e63"
        }
    }
}

def verify(record,asset):
    pin=PINS[asset]
    if record.get("archive_sha256")!=pin["archive_sha256"] or record.get("files")!=pin["files"] or record.get("dimensions")!={name:pin["dimensions"] for name in pin["files"]}:
        raise ValueError("Photographic source differs from verified bytes: "+asset)
