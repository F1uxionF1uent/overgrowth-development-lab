"""Create the original White Rim mono PCM cues from stable oscillators."""
import argparse
import math
from pathlib import Path
import struct
import wave

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "mod/Data/Sounds/f1ux-arena"
RATE = 22050
CUES = {
    "start": (440.0, 554.37, 0.18),
    "gate": (523.25, 659.25, 0.24),
    "win": (587.33, 880.0, 0.34),
    "lost": (330.0, 246.94, 0.27),
}

def samples(first, second, length):
    frames = round(RATE * length)
    for i in range(frames):
        time = i / RATE
        blend = (1 + math.tanh(64 * (time - length * .37))) / 2
        env = math.sin(math.pi * min(1.0, time/length)) ** 1.6
        v = (1-blend)*math.sin(math.tau*first*time) + blend*math.sin(math.tau*second*time)
        yield round(10000 * env * v)

def output(check=False):
    if not check:
        OUT.mkdir(parents=True, exist_ok=True)
    for label, data in CUES.items():
        file = OUT / (label + ".wav")
        payload = b"".join(struct.pack("<h", val) for val in samples(*data))
        if check:
            with wave.open(str(file), "rb") as track:
                if (track.getnchannels(), track.getsampwidth(), track.getframerate()) != (1,2,RATE):
                    raise ValueError(f"Cue format changed: {file}")
                actual = track.readframes(track.getnframes())
                if len(actual) != len(payload) or any(abs(a[0]-b[0]) > 1 for a,b in zip(
                        struct.iter_unpack("<h", actual), struct.iter_unpack("<h", payload), strict=True)):
                    raise ValueError(f"Cue samples differ: {file}")
        else:
            with file.open("xb") as stream, wave.open(stream,"wb") as track:
                track.setnchannels(1)
                track.setsampwidth(2)
                track.setframerate(RATE)
                track.writeframes(payload)
    print(f"{len(CUES)} original PCM cues {'verified' if check else 'generated'}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    output(parser.parse_args().check)
