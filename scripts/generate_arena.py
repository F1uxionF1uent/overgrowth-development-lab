"""Generate the original White Rim geometry, image fixtures and native XML."""
import argparse
import json
from math import cos, pi, sin, sqrt
from pathlib import Path
import struct
import xml.etree.ElementTree as ET
import zlib

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "mod/Data"
SPEC = ROOT / "design/levels/white-rim.json"
NS = "f1ux-arena"
COLORS = {
    "island": ((107, 143, 92), (53, 78, 72)),
    "beacon-a": ((51, 194, 187), (20, 66, 76)),
    "beacon-b": ((250, 166, 67), (109, 57, 35)),
    "stone": ((92, 115, 132), (42, 57, 73)),
    "cloud": ((215, 231, 241), (145, 178, 197)),
}
# Each ring is (height, radius x, radius z). k is the side count.
GEOMETRY = {
    "island": (14, ((-4, 2.0, 2.1), (-2.9, 6.3, 6.7), (-1.3, 11.0, 9.75), (1, 11.3, 10.5))),
    "beacon-a": (8, ((-0.18, 1.0, 1.0), (0.05, 1.0, 1.0), (0.25, 0.79, 0.79))),
    "beacon-b": (8, ((-0.18, 1.0, 1.0), (0.05, 1.0, 1.0), (0.25, 0.79, 0.79))),
    "stone": (7, ((-0.48, 0.42, 0.53), (-0.11, 0.73, 0.63), (0.58, 0.45, 0.37))),
    "cloud": (11, ((-0.9, 2.2, 2.2), (-0.4, 7.2, 5.1), (0.3, 7.0, 5.7), (1, 4.5, 4.3), (1.45, 2.0, 2.0))),
}

def solid(name, sides, rings):
    vertices = []
    for layer, (height, rx, rz) in enumerate(rings):
        for part in range(sides):
            angle = 2 * pi * part / sides
            variation = 1.0 + 0.07 * sin(3 * angle + layer * 0.87)
            vertices.append((rx * cos(angle) * variation, height, rz * sin(angle) * variation))
    triangles = []
    for layer in range(len(rings) - 1):
        for part in range(sides):
            a = layer * sides + part
            b = layer * sides + (part + 1) % sides
            c, d = a + sides, b + sides
            triangles.extend([(a, c, b), (b, c, d)])
    first_top = (len(rings) - 1) * sides
    for i in range(1, sides - 1):
        triangles.append((0, i, i + 1))
        triangles.append((first_top, first_top + i + 1, first_top + i))

    def normal(a, b, c):
        u = [b[i] - a[i] for i in range(3)]
        v = [c[i] - a[i] for i in range(3)]
        n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
        length = sqrt(sum(x * x for x in n))
        return [x / length for x in n]

    out = [f"# Original White Rim asset {name}", f"o {name}"]
    out.extend("v {:.5f} {:.5f} {:.5f}".format(*v) for v in vertices)
    for i, triangle in enumerate(triangles, 1):
        a, b, c = triangle
        out.append("vn {:.6f} {:.6f} {:.6f}".format(*normal(vertices[a], vertices[b], vertices[c])))
        # Top faces sample the upper half of the texture. Side UVs remain nondegenerate.
        region = 0.52 if a >= first_top and b >= first_top and c >= first_top else 0.02
        out.extend((f"vt 0.02 {region:.3f}", f"vt 0.98 {region:.3f}", f"vt 0.52 {region + 0.46:.3f}"))
        out.append("f " + " ".join(f"{v + 1}/{3 * (i - 1) + j}/{i}" for j, v in enumerate(triangle, 1)))
    return ("\n".join(out) + "\n").encode()

def png(width, height, color):
    def chunk(kind, data):
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    rows = b"".join(b"\0" + bytes(channel for x in range(width) for channel in color(x, y))
                    for y in range(height))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(rows, 9)) + chunk(b"IEND", b""))

def tint(top, side):
    def pixel(x, y):
        base = top if y < 32 else side
        shade = ((x * 7 + y * 11 + x * y) % 17) - 8
        return tuple(max(0, min(255, value + shade)) for value in base)
    return pixel

def preview(x, y):
    dx, dy = x - 96, y - 64
    if (dx / 57) ** 2 + (dy / 17) ** 2 < 1:
        if (x - 67) ** 2 + (y - 65) ** 2 <= 7 ** 2:
            return (63, 220, 197)
        if (x - 124) ** 2 + (y - 60) ** 2 <= 6 ** 2:
            return (248, 177, 88)
        return (113, 151, 108)
    if 64 <= y < 101 and abs(dx) < 56 * (101 - y) / 37:
        return (66, 89, 86)
    if y > 90 and (x + y) % 44 < 33:
        return (180, 205, 227)
    return (87 + y // 3, 125 + y // 4, 166 + y // 5)

def sky_pixel(x, y):
    elevation = (127.5 - y) / 127.5
    horizon = max(0.0, 1.0 - abs(elevation) * 2.1)
    east = (1 + cos(2 * pi * (x / 512 - 0.16))) / 2
    stripe = max(0.0, 0.17 - abs(elevation + 0.16 + 0.05 * sin(2 * pi * x / 512)))
    glow = 0.20 * east * horizon + 1.8 * stripe
    return tuple(min(255, round(base + horizon * soft + glow * light))
                 for base, soft, light in ((58, 65, 105), (94, 55, 77), (144, 44, 55)))

def xml_bytes(element):
    ET.indent(element, space="    ")
    return ET.tostring(element, encoding="utf-8", xml_declaration=True) + b"\n"

def child(parent, tag, text):
    ET.SubElement(parent, tag).text = text

def make_object(name):
    item = ET.Element("Object")
    for tag, value in (
        ("Model", f"Data/Models/{NS}/{name}.obj"),
        ("ColorMap", f"Data/Textures/{NS}/{name}.png"),
        ("NormalMap", f"Data/Textures/{NS}/normal.png"),
        ("ShaderName", "envobject #TANGENT"),
        ("label", name.replace("-", " ").title()),
    ):
        child(item, tag, value)
    if name == "cloud":
        ET.SubElement(item, "flags", no_collision="true")
    return xml_bytes(item)

def make_level(level):
    root = ET.Element("Level")
    for key, value in (
        ("Type", "saved"), ("Name", level["title"]), ("Description", level["description"]),
        ("Shader", "post"), ("Shadows", "true"), ("Script", NS + "/arena.as"),
    ):
        child(root, key, value)
    sky = ET.SubElement(root, "Sky")
    child(sky, "DomeTexture", f"Data/Textures/{NS}/sky.png")
    child(sky, "SunAngularRad", "0.12")
    child(sky, "SunColorAngle", "52")
    ET.SubElement(sky, "RayToSun", r0="0.35", r1="0.87", r2="-0.35")
    child(sky, "SkyRotation", "0")
    ET.SubElement(root, "OutOfDate", NavMesh="true")
    actors = ET.SubElement(root, "ActorObjects")
    for number, name, x, y, z, sx, sy, sz in level["objects"]:
        props = {"id": str(number), "type_file": f"Data/Objects/{NS}/{name}.xml"}
        props.update({f"t{i}": str(v) for i, v in enumerate((x, y, z))})
        props.update({f"s{i}": str(v) for i, v in enumerate((sx, sy, sz))})
        props.update({f"r{i}": str(int(i % 5 == 0)) for i in range(16)})
        ET.SubElement(ET.SubElement(actors, "EnvObject", props), "parameters")
    return xml_bytes(root)

def outputs():
    spec = json.loads(SPEC.read_text(encoding="utf-8"))
    for name, dimensions in GEOMETRY.items():
        yield DATA / f"Models/{NS}/{name}.obj", solid(name, *dimensions)
        yield DATA / f"Objects/{NS}/{name}.xml", make_object(name)
        yield DATA / f"Textures/{NS}/{name}.png", png(64, 64, tint(*COLORS[name]))
    yield DATA / f"Textures/{NS}/normal.png", png(4, 4, lambda x, y: (128, 128, 255))
    yield DATA / f"Textures/{NS}/sky.png", png(512, 256, sky_pixel)
    yield DATA / f"Images/{NS}/thumbnail.png", png(192, 128, preview)
    for name, level in spec["levels"].items():
        yield DATA / f"Levels/{NS}/{name}.xml", make_level(level)

def main(check):
    count = 0
    for path, payload in outputs():
        count += 1
        if check:
            if not path.is_file() or path.read_bytes() != payload:
                raise SystemExit(f"Arena artifact differs from generator: {path.relative_to(ROOT)}")
        else:
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as out:
                out.write(payload)
    print(f"{count} original arena files {'match' if check else 'created'}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    main(parser.parse_args().check)
