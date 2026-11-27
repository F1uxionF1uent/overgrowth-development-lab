// Runs the actual mod script on pinned AngelScript with fixture-only host functions.
#include "angelscript.h"
#include "scriptarray.h"
#include "scriptstdstring.h"
#include "tinyxml.h"

#include <algorithm>
#include <fstream>
#include <iostream>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

using std::string;

struct Vec3 { float x, y, z; };
struct FixtureObject { Vec3 pos; };
struct FixtureCharacter { int knockout; };
struct FixtureCamera { Vec3 pos; Vec3 facing; };

static FixtureCamera camera{{0, 2, 0}, {0, 0, -1}};
static FixtureCharacter subject{1};
static std::map<int, FixtureObject> objects;
static std::map<string, string> hud;
static std::vector<string> logs;
static std::vector<string> sounds;
static string pressed;
static bool menu_paused = false;
static bool character_loaded = false;
static float ui_time = 1.0f;
static float time_step = 1.0f / 120.0f;
static asQWORD ticks = 0;
static asIScriptEngine* engine;

static void Require(bool condition, const string& error) {
    if (!condition) throw std::runtime_error(error);
}

static void Registered(int result, const string& declaration) {
    Require(result >= 0, declaration + " registration failed: " + std::to_string(result));
}

static void Diagnostic(const asSMessageInfo* message, void*) {
    std::cerr << message->section << ':' << message->row << ':' << message->col << ' '
              << message->message << '\n';
}

static void GetPosition(asIScriptGeneric* call) {
    call->SetReturnObject(&static_cast<FixtureCamera*>(call->GetObject())->pos);
}
static void GetFacing(asIScriptGeneric* call) {
    call->SetReturnObject(&static_cast<FixtureCamera*>(call->GetObject())->facing);
}
static void GetTranslation(asIScriptGeneric* call) {
    call->SetReturnObject(&static_cast<FixtureObject*>(call->GetObject())->pos);
}
static bool HasObject(int id) { return objects.count(id) == 1; }
static FixtureObject* GetObject(int id) { return HasObject(id) ? &objects.at(id) : nullptr; }
static int CharacterCount() { return character_loaded ? 1 : 0; }
static FixtureCharacter* GetCharacter(int id) { return id == 0 && character_loaded ? &subject : nullptr; }
static int GetIntVar(string key, FixtureCharacter* entry) { return key == "knocked_out" ? entry->knockout : 0; }
static bool GetKey(int player, const string& key, asDWORD flags) {
    return player == 0 && (flags & 3) != 0 && key == pressed;
}
static bool GetMenuPaused() { return menu_paused; }
static void RecordDebug(string key, string message, float lifetime) {
    Require(lifetime > 0, "debug text requires a positive lifetime");
    hud[key] = message;
}
static void RecordLog(int, const string& event) { logs.push_back(event); }
static int PlaySound(string path) { sounds.push_back(path); return 0; }
static string GetVersion() { return "standalone-fixture"; }
static asQWORD Counter() { return ++ticks; }
static asQWORD Frequency() { return 1000000; }
static string FloatString(float value, int places) {
    std::ostringstream formatted;
    formatted.setf(std::ios::fixed);
    formatted.precision(places);
    formatted << value;
    return formatted.str();
}
static CScriptArray* ObjectIds() {
    auto* arr = CScriptArray::Create(engine->GetTypeInfoByDecl("array<int>"));
    for (const auto& object : objects) {
        int id = object.first;
        arr->InsertLast(&id);
    }
    return arr;
}

static void RegisterFixture() {
    Registered(engine->SetMessageCallback(asFUNCTION(Diagnostic), nullptr, asCALL_CDECL), "diagnostics");
    RegisterStdString(engine);
    RegisterScriptArray(engine, true);
    Registered(engine->RegisterObjectType("vec3", sizeof(Vec3), asOBJ_VALUE | asOBJ_POD |
                                          asOBJ_APP_CLASS | asOBJ_APP_CLASS_ALLFLOATS), "vec3");
    Registered(engine->RegisterObjectProperty("vec3", "float x", asOFFSET(Vec3, x)), "vec3.x");
    Registered(engine->RegisterObjectProperty("vec3", "float y", asOFFSET(Vec3, y)), "vec3.y");
    Registered(engine->RegisterObjectProperty("vec3", "float z", asOFFSET(Vec3, z)), "vec3.z");
    Registered(engine->RegisterObjectType("Camera", 0, asOBJ_REF | asOBJ_NOHANDLE), "Camera");
    Registered(engine->RegisterObjectMethod("Camera", "vec3 GetPos()", asFUNCTION(GetPosition), asCALL_GENERIC), "camera position");
    Registered(engine->RegisterObjectMethod("Camera", "vec3 GetFacing()", asFUNCTION(GetFacing), asCALL_GENERIC), "camera facing");
    Registered(engine->RegisterGlobalProperty("Camera camera", &camera), "camera");
    Registered(engine->RegisterObjectType("Object", 0, asOBJ_REF | asOBJ_NOCOUNT), "Object");
    Registered(engine->RegisterObjectMethod("Object", "vec3 GetTranslation()", asFUNCTION(GetTranslation), asCALL_GENERIC), "object translation");
    Registered(engine->RegisterObjectType("MovementObject", 0, asOBJ_REF | asOBJ_NOCOUNT), "MovementObject");
    Registered(engine->RegisterObjectMethod("MovementObject", "int GetIntVar(string var_name)",
                                          asFUNCTION(GetIntVar), asCALL_CDECL_OBJLAST), "character state");
    Registered(engine->RegisterEnum("LogType"), "LogType");
    Registered(engine->RegisterEnumValue("LogType", "info", 1), "LogType info");
    Registered(engine->RegisterEnum("KeyboardInputModeFlag"), "KeyboardInputModeFlag");
    Registered(engine->RegisterEnumValue("KeyboardInputModeFlag", "KIMF_PLAYING", 1), "input playing");
    Registered(engine->RegisterEnumValue("KeyboardInputModeFlag", "KIMF_LEVEL_EDITOR_GENERAL", 2), "input editor");

    Registered(engine->RegisterGlobalProperty("float ui_time", &ui_time), "ui_time");
    Registered(engine->RegisterGlobalProperty("float time_step", &time_step), "time_step");
    Registered(engine->RegisterGlobalFunction("bool ObjectExists(int id)", asFUNCTION(HasObject), asCALL_CDECL), "ObjectExists");
    Registered(engine->RegisterGlobalFunction("Object@ ReadObjectFromID(int)", asFUNCTION(GetObject), asCALL_CDECL), "ReadObjectFromID");
    Registered(engine->RegisterGlobalFunction("array<int>@ GetObjectIDs()", asFUNCTION(ObjectIds), asCALL_CDECL), "GetObjectIDs");
    Registered(engine->RegisterGlobalFunction("int GetNumCharacters()", asFUNCTION(CharacterCount), asCALL_CDECL), "GetNumCharacters");
    Registered(engine->RegisterGlobalFunction("MovementObject@ ReadCharacter(int index)", asFUNCTION(GetCharacter), asCALL_CDECL), "ReadCharacter");
    Registered(engine->RegisterGlobalFunction("bool GetInputPressedFiltered(int controller_id, const string &in input_label, uint filter)",
                                               asFUNCTION(GetKey), asCALL_CDECL), "filtered input");
    Registered(engine->RegisterGlobalFunction("bool GetMenuPaused()", asFUNCTION(GetMenuPaused), asCALL_CDECL), "GetMenuPaused");
    Registered(engine->RegisterGlobalFunction("void Log(LogType level, const string &in str)",
                                               asFUNCTION(RecordLog), asCALL_CDECL), "Log");
    Registered(engine->RegisterGlobalFunction("void DebugText(string key, string display_text, float lifetime)",
                                               asFUNCTION(RecordDebug), asCALL_CDECL), "DebugText");
    Registered(engine->RegisterGlobalFunction("int PlaySound(string path)", asFUNCTION(PlaySound), asCALL_CDECL), "PlaySound");
    Registered(engine->RegisterGlobalFunction("string GetBuildVersionShort()", asFUNCTION(GetVersion), asCALL_CDECL), "build version");
    Registered(engine->RegisterGlobalFunction("uint64 GetPerformanceCounter()", asFUNCTION(Counter), asCALL_CDECL), "performance counter");
    Registered(engine->RegisterGlobalFunction("uint64 GetPerformanceFrequency()", asFUNCTION(Frequency), asCALL_CDECL), "frequency");
    Registered(engine->RegisterGlobalFunction("string FloatString(float val, int digits)", asFUNCTION(FloatString), asCALL_CDECL), "format float");
}

static void Run(asIScriptModule* mod, const string& declaration, string argument = "", int flag = 0) {
    auto* fn = mod->GetFunctionByDecl(declaration.c_str());
    Require(fn != nullptr, "missing callback " + declaration);
    auto* context = engine->CreateContext();
    const int prepared = context->Prepare(fn);
    if (prepared >= 0 && fn->GetParamCount() > 0) {
        if (declaration.find("string") != string::npos) context->SetArgObject(0, &argument);
        else context->SetArgDWord(0, flag);
    }
    const int executed = prepared >= 0 ? context->Execute() : prepared;
    const string details = context->GetExceptionString() ? context->GetExceptionString() : "";
    context->Release();
    Require(executed == asEXECUTION_FINISHED, declaration + " failed: " + details + " #" + std::to_string(executed));
}

static void Step(asIScriptModule* mod, string key = "", int paused = 1) {
    pressed = key;
    ui_time += 0.26f;
    Run(mod, "void Update(int)", "", paused);
    pressed.clear();
}

static void HasEvent(const string& prefix) {
    Require(std::any_of(logs.begin(), logs.end(), [&](const string& item) {
        return item.find(prefix) == 0;
    }), "missing log " + prefix);
}

static void LoadLevel(const string& root, const char* path) {
    TiXmlDocument document;
    Require(document.LoadFile((root + "/Data/Levels/" + path).c_str()), "TinyXML failed for level");
    auto* level = document.RootElement();
    Require(level && string(level->Value()) == "Level", "wrapped level format");
    auto* script = level->FirstChildElement("Script");
    Require(script && script->GetText() && string(script->GetText()) == "f1ux-arena/arena.as", "level script path");
    auto* records = level->FirstChildElement("ActorObjects");
    Require(records, "ActorObjects");
    objects.clear();
    for (auto* object = records->FirstChildElement("EnvObject"); object; object = object->NextSiblingElement("EnvObject")) {
        int id = -1;
        Vec3 pos{};
        Require(object->QueryIntAttribute("id", &id) == TIXML_SUCCESS && id >= 0, "entity id");
        Require(object->QueryFloatAttribute("t0", &pos.x) == TIXML_SUCCESS, "entity x");
        Require(object->QueryFloatAttribute("t1", &pos.y) == TIXML_SUCCESS, "entity y");
        Require(object->QueryFloatAttribute("t2", &pos.z) == TIXML_SUCCESS, "entity z");
        Require(objects.emplace(id, FixtureObject{pos}).second, "unique entity id");
    }
    Require(objects.count(11) && objects.count(12), "both beacon fixtures");
}

static void Verify(const string& root) {
    TiXmlDocument manifest;
    Require(manifest.LoadFile((root + "/mod.xml").c_str()), "TinyXML failed for manifest");
    const auto* first = manifest.RootElement()->FirstChildElement("Level");
    Require(first && first->Attribute("path"), "first modern manifest level");
    LoadLevel(root, first->Attribute("path"));
    Require(objects.size() == 14, "arena object count");

    std::ifstream stream(root + "/Data/Scripts/f1ux-arena/arena.as");
    Require(bool(stream), "open arena.as");
    std::ostringstream content;
    content << stream.rdbuf();
    auto* mod = engine->GetModule("white_rim", asGM_ALWAYS_CREATE);
    Registered(mod->AddScriptSection("arena.as", content.str().c_str()), "add arena");
    Registered(mod->Build(), "compile actual arena script");
    Run(mod, "void Init(string)", "floating_arena");
    HasEvent("[WhiteRim] init floating_arena");
    Step(mod, "f7");
    HasEvent("[WhiteRim] seek gate A");
    camera.pos = {5, 2, -3};
    Step(mod, "f7");
    Require(hud.at("white-rim.drill").find("seek gate A") != string::npos, "gate B before A ignored");
    camera.pos = {-5, 2, 3};
    Step(mod, "f7");
    HasEvent("[WhiteRim] seek gate B");
    camera.pos = {5, 2, -3};
    Step(mod, "f7");
    HasEvent("[WhiteRim] won");
    Step(mod, "f8");
    Require(hud.at("white-rim.drill").find("ready") != string::npos, "F8 returned to ready");
    Step(mod, "f7");
    camera.pos = {15, 2, 0};
    Step(mod);
    HasEvent("[WhiteRim] lost");
    Run(mod, "void ReceiveMessage(string)", "f1ux.reset");
    Step(mod);
    Require(hud.at("white-rim.drill").find("ready") != string::npos, "message reset");
    hud.clear();
    Step(mod, "f10");
    Require(hud.count("white-rim.drill") && !hud.count("white-rim.camera"), "probe toggle off, drill caption retained");
    Step(mod, "f10");
    Require(hud.count("white-rim.camera") && hud.count("white-rim.object") &&
            hud.count("white-rim.performance"), "camera/object/counter probes");

    Require(sounds.size() == 5, "one sound per state transition");
    for (const auto& cue : sounds) Require(bool(std::ifstream(root + "/" + cue)), "packaged sound: " + cue);
    Step(mod, "f9");
    camera.pos = {0, 2, 0};
    Step(mod, "f7");
    Require(sounds.size() == 5 && hud.at("white-rim.drill").find("off") != string::npos,
            "mute suppresses audio while retaining captions");

    hud.clear();
    const auto* second = first->NextSiblingElement("Level");
    Require(second && second->Attribute("path"), "workbench manifest entry");
    LoadLevel(root, second->Attribute("path"));
    Require(objects.size() == 6, "workbench object count");
    Run(mod, "void Init(string)", "phoenix_workbench");
    character_loaded = true;
    Step(mod);
    Require(!hud.count("white-rim.drill"), "workbench does not run drill");
    Require(hud.at("white-rim.combat").find("flag 1") != string::npos, "optional character probe");
    hud.clear();
    menu_paused = true;
    Step(mod, "f7");
    Require(hud.empty(), "menu pause gates diagnostics and input");
}

int main(int argc, char** argv) {
    if (argc != 2) return 2;
    engine = asCreateScriptEngine();
    if (!engine) return 2;
    int code = 0;
    try {
        RegisterFixture();
        Verify(argv[1]);
        std::cout << "PASS: pinned TinyXML loader and actual AngelScript package, two manifests, gate order, "
                     "victory, defeat, resets, pause and workbench probes (fixture host)\n";
    } catch (const std::exception& failure) {
        std::cerr << failure.what() << '\n';
        code = 1;
    }
    engine->ShutDownAndRelease();
    return code;
}
