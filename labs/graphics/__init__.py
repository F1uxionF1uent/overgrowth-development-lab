"""Offline visual math, budgets and usability measures."""
from math import exp, log10
from labs.mathematics import lerp, rounded
from labs.mathematics import vectors as v
from labs.registry import lab

@lab("lambert")
def lambert(normal, light, albedo, ambient):
    strength = max(0,v.dot(v.unit(normal),v.unit(light)))
    return {"lambert": round(strength,6), "color": rounded(a * min(1,ambient+strength) for a in albedo)}

@lab("fog")
def fog(color, haze, density, distance):
    if density < 0 or distance < 0:
        raise ValueError("optical distance and density must be nonnegative")
    visibility = exp(-density*distance)
    return {"transmittance": round(visibility,6), "color": rounded(lerp(haze,color,visibility))}

@lab("visibility")
def visibility(planes, centre, radius):
    if radius < 0:
        raise ValueError("sphere radius must be nonnegative")
    distances = [(v.dot(normal,centre) + offset)/v.length(normal) for normal,offset in planes]
    return {"rejected_by": [i for i,d in enumerate(distances) if d < -radius],
            "visible": all(d >= -radius for d in distances)}

@lab("lod")
def lod(distances, near_limit, far_limit, margin):
    if near_limit < 0 or far_limit <= near_limit or margin < 0 or 2*margin >= far_limit-near_limit:
        raise ValueError("invalid LOD limits or overlapping transition bands")
    level = 0
    trace = []
    for distance in distances:
        if level == 0 and distance > near_limit+margin:
            level = 1
        if level == 1 and distance > far_limit+margin:
            level = 2
        if level == 2 and distance < far_limit-margin:
            level = 1
        if level == 1 and distance < near_limit-margin:
            level = 0
        trace.append(level)
    return {"levels": trace}

@lab("contrast")
def contrast(first, second):
    def luminance(rgb):
        linear = [(value/255)/12.92 if value/255 <= 0.04045 else ((value/255+0.055)/1.055)**2.4 for value in rgb]
        return v.dot(linear,(0.2126,0.7152,0.0722))
    dark,light = sorted((luminance(first),luminance(second)))
    ratio = (light+0.05)/(dark+0.05)
    return {"ratio": round(ratio,6), "passes_4_5": ratio >= 4.5}

@lab("audio")
def audio(distance, baseline, duck_db=0):
    if distance <= 0 or baseline <= 0:
        raise ValueError("positive listening distances required")
    gain = min(1,baseline/distance)
    gain_db = 20*log10(gain) - duck_db
    return {"gain_db": round(gain_db,6), "amplitude": round(10**(gain_db/20),6)}

@lab("assets-memory")
def assets_memory(images):
    total = 0
    for width,height,bytes_per_pixel,mips in images:
        if min(width,height,bytes_per_pixel) <= 0:
            raise ValueError("invalid texture dimensions")
        while True:
            total += width*height*bytes_per_pixel
            if not mips or width == height == 1:
                break
            width,height = max(1,width//2),max(1,height//2)
    return {"bytes": total, "mib": round(total/(1024*1024),6)}
