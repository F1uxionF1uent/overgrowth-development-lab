// White Rim v0.1. Each level gets its own script context.
enum DrillState { Ready, GateOne, GateTwo, Won, Lost }
DrillState drill = Ready;
bool sandbox = false;
bool show_probe = true;
bool sound_enabled = true;
float next_sample = 0.0f;
int transitions = 0;

const int pad_a = 11;
const int pad_b = 12;

string StateName(DrillState state) {
    if (state == Ready) return "ready";
    if (state == GateOne) return "seek gate A";
    if (state == GateTwo) return "seek gate B";
    if (state == Won) return "won";
    return "lost";
}

bool CloseToPad(vec3 probe, int object_id) {
    if (!ObjectExists(object_id)) return false;
    Object@ pad = ReadObjectFromID(object_id);
    if (pad is null) return false;
    vec3 position = pad.GetTranslation();
    float dx = probe.x - position.x;
    float dz = probe.z - position.z;
    return dx * dx + dz * dz <= 7.5625f &&
           probe.y >= position.y - 0.5f && probe.y <= position.y + 8.0f;
}

DrillState NextState(DrillState current, bool interact, bool beyond_rim, bool at_a, bool at_b) {
    if (current == Ready && interact) return GateOne;
    if (current != GateOne && current != GateTwo) return current;
    if (beyond_rim) return Lost;
    if (current == GateOne && interact && at_a) return GateTwo;
    if (current == GateTwo && interact && at_b) return Won;
    return current;
}

bool Pressed(const string &in label) {
    return GetInputPressedFiltered(0, label, KIMF_PLAYING | KIMF_LEVEL_EDITOR_GENERAL);
}

void Signal(DrillState state) {
    if (!sound_enabled) return;
    if (state == GateOne) PlaySound("Data/Sounds/f1ux-arena/start.wav");
    if (state == GateTwo) PlaySound("Data/Sounds/f1ux-arena/gate.wav");
    if (state == Won) PlaySound("Data/Sounds/f1ux-arena/win.wav");
    if (state == Lost) PlaySound("Data/Sounds/f1ux-arena/lost.wav");
}

void ResetDrill() {
    drill = Ready;
    transitions = 0;
    next_sample = 0.0f;
    Log(info, "[WhiteRim] reset");
}

void Init(string level_name) {
    sandbox = level_name == "phoenix_workbench";
    ResetDrill();
    Log(info, "[WhiteRim] init " + level_name + " build " + GetBuildVersionShort());
}

void ReceiveMessage(string message) {
    if (message == "f1ux.reset" || message == "reset") ResetDrill();
}

void Update(int is_paused) {
    if (GetMenuPaused()) return;
    if (Pressed("f10")) show_probe = !show_probe;
    if (Pressed("f8")) ResetDrill();
    if (Pressed("f9")) {
        sound_enabled = !sound_enabled;
        next_sample = 0.0f;
    }
    vec3 probe = camera.GetPos();
    float elapsed = ui_time;
    if (!sandbox) {
        bool outside = probe.x * probe.x + probe.z * probe.z > 196.0f || probe.y < -5.0f;
        DrillState next = NextState(drill, Pressed("f7"), outside,
                                    CloseToPad(probe, pad_a), CloseToPad(probe, pad_b));
        if (next != drill) {
            drill = next;
            transitions += 1;
            Signal(drill);
            Log(info, "[WhiteRim] " + StateName(drill));
            next_sample = 0.0f;
        }
    }

    if (elapsed < next_sample) return;
    next_sample = elapsed + 0.25f;


    if (!sandbox) {
        DebugText("white-rim.drill", "White Rim | " + StateName(drill) +
                  " | F7 interact | F8 reset | F9 cue " + (sound_enabled ? "on" : "off") +
                  " | transitions " + transitions, 0.75f);
    }
    if (!show_probe) return;

    uint64 frequency = GetPerformanceFrequency();
    uint64 start = GetPerformanceCounter();
    array<int>@ ids = GetObjectIDs();
    int count = ids is null ? 0 : int(ids.length());
    int characters = GetNumCharacters();
    vec3 facing = camera.GetFacing();
    DebugText("white-rim.scene", "Objects " + count + " | Characters " + characters +
              " | paused " + is_paused + " | dt " + FloatString(time_step * 1000.0f, 2) + " ms", 0.75f);
    DebugText("white-rim.camera", "Camera " + FloatString(probe.x, 1) + ", " +
              FloatString(probe.y, 1) + ", " + FloatString(probe.z, 1) +
              " | facing " + FloatString(facing.x, 1) + ", " + FloatString(facing.y, 1) +
              ", " + FloatString(facing.z, 1), 0.75f);
    int inspected_id = -1;
    if (count > 0 && ObjectExists(ids[0])) {
        inspected_id = ids[0];
        Object@ inspected = ReadObjectFromID(inspected_id);
        if (inspected !is null) {
            vec3 origin = inspected.GetTranslation();
            DebugText("white-rim.object", "Object #" + inspected_id + " at " +
                      FloatString(origin.x, 1) + ", " + FloatString(origin.y, 1) + ", " +
                      FloatString(origin.z, 1), 0.75f);
        }
    }
    if (characters > 0) {
        MovementObject@ subject = ReadCharacter(0);
        if (subject !is null) {
            DebugText("white-rim.combat", "Character sample | knockout flag " +
                      subject.GetIntVar("knocked_out"), 0.75f);
        }
    }
    if (frequency > 0) {
        double duration_us = double(GetPerformanceCounter() - start) * 1000000.0 / double(frequency);
        DebugText("white-rim.performance", "Sampler work " +
                  FloatString(float(duration_us), 1) + " us | F10 toggle", 0.75f);
    }
}
