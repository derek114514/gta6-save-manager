"""Where GTA VI PC runners and launchers keep their saves (data\\7952987A\\saves).

Collected 2026-12-13 from the runners' own READMEs and from the detection code of
XSEmu (launcher/src/core/RunnerDetect.cpp), AmericasLauncher (MainWindow.SaveBackup.cs,
MainWindow.CNF.cs, RunnerService.cs), ViceLauncher (runners.json) and
GTA 6 Save to Anything. Add a row here when a new runner appears.

Every runner is VIctory or larp underneath, so the save layout is always the same; only the
folder that holds data\\ differs. Many forks share one of the "homes" below.
"""

# --------------------------------------------------------------------------- fixed homes
# key, display name, data folder candidates (a "*" is globbed), environment overrides.
# An override is (VARIABLE, sub): sub "" means the variable names the data folder itself,
# sub "data" means it names the runner's home and saves are in <home>\data.
HOMES = [
    ("victory", "VIctory / VIctory-NVIDIA / Foxhound / SandBar / VIctory-LITE / lowmem / xmem / rx580 / Turing / Intel-Arc",
     [r"%LOCALAPPDATA%\victory\data"], [("VICTORY_DATA_DIR", ""), ("VICTORY_HOME", "data"), ("DATA_DIR", "")]),
    ("darner", "Darner (VIctory-NVIDIA)",
     [r"%LOCALAPPDATA%\darner\data"], [("DARNER_DATA_DIR", ""), ("DARNER_HOME", "data")]),
    ("larp", "larp / LarpCity / VODKA (vodka.exe) / MiniXS / larp-amd / larpcity-neo",
     [r"%LOCALAPPDATA%\larp\data"], [("LARP_DATA_DIR", "")]),
    ("vodka", {"zh": "VODKA（启动器）", "en": "VODKA (launcher)"},
     [r"%APPDATA%\app.skuza.vodka\data"], []),
    ("vodka-rdna", {"zh": "vodka-rdna（启动器）", "en": "vodka-rdna (launcher)"},
     [r"%APPDATA%\app.vglalala.vodka-rdna\data"], []),
    ("gimzzy", "GIMZZY Larp",
     [r"%APPDATA%\GimzzyLarp\data"], []),
    ("gimzzy-al", "GIMZZY (AmericasLauncher)",
     [r"%LOCALAPPDATA%\gimzzylarp\data"], []),
    ("cnf-community", "Larpcity Community (AmericasLauncher)",
     [r"%LOCALAPPDATA%\CNF-Larp-Community\data"], []),
    ("cnf-amd", "Larp-AMD (AmericasLauncher)",
     [r"%LOCALAPPDATA%\CNF-Larp-AMD\data"], []),
    ("cnf", "Original CNF (AmericasLauncher)",
     [r"%LOCALAPPDATA%\CNF-Larp\data"], []),
    ("revictory", "ReVIctory",
     [r"%LOCALAPPDATA%\revictory\data"], []),
    ("clancy", "Clancy",
     [r"%LOCALAPPDATA%\clancy\data"], [("CLANCY_DATA_DIR", "")]),
    ("jaxe", "JAXE",
     [r"%LOCALAPPDATA%\jaxe\data"], [("JAXE_DATA_DIR", "")]),
    ("vice-tay", "Vice-Tay",
     [r"%LOCALAPPDATA%\vice-tay\data"], []),
    ("kelvaroq", "Kelvaroq",
     [r"%LOCALAPPDATA%\Kelvaroq\data"], []),
    ("mandy", "Mandy (Project Leonida)",
     [r"%LOCALAPPDATA%\Leonida\d3d12\data"], [("LEONIDA_DATA_DIR", "")]),
    ("bogdy", "victory-bogdy",
     [r"%LOCALAPPDATA%\VIctoryBogdy\data"], []),
    ("justcity", "JustCity",
     [r"%LOCALAPPDATA%\JustCity\data"], []),
    ("kestrel", "kestrel-next",
     [r"%LOCALAPPDATA%\kestrel-next\data"], [("KN_DATA_DIR", "")]),
    ("leila", "Leila",
     [r"%LOCALAPPDATA%\Leila\data"], [("LEILA_DATA_DIR", "")]),
    ("revive", "ReVive (VictoryX)",
     [r"%LOCALAPPDATA%\VictoryX\game\data"], [("VICTORYX_DATA_DIR", "")]),
    ("vilauncher", "VILauncher",
     [r"%LOCALAPPDATA%\VILauncher\data"], []),
    # runner managers that keep one folder per runner
    ("xsemu", "XSEmu",
     [r"%LOCALAPPDATA%\XSEmu\runners\*\data"], [("XSEMU_RUNNERS_DIR", "*\\data")]),  # see XSEMU_RUNNERS
    ("americas", "AmericasLauncher",
     [r"%LOCALAPPDATA%\AmericasLauncher\*\data"], []),
]

# XSEmu Launcher's catalog (runners/catalog.json): each runner lives in <runners>\<id> and is started
# with its data variable (LARP_DATA_DIR, CLANCY_DATA_DIR, JAXE_DATA_DIR, VICTORY_DATA_DIR,
# DARNER_DATA_DIR) = <runners>\<id>\data. All of them use the same container layout, so a save is
# carried between them by copying it (XSEmu's own SaveTransfer does the same).
XSEMU_RUNNERS = {
    "larp": "larp (CNF)", "larp-gimzzy": "larp (GIMZZY)", "larp-community": "larp (Community)",
    "larp-community-amd": "larp (Community, AMD)", "larp-amd": "larp (AMD)", "clancy": "Clancy",
    "vodka": "VODKA", "vodka-rdna": "vodka-rdna", "jaxe": "JAXE", "sandbar": "VIctory SandBar",
    "darner": "Darner", "victory-lite": "VIctory LITE 4 GB",
}
XSEMU_RUNNERS_DIRS = [r"%LOCALAPPDATA%\XSEmu\runners"]  # plus XSEMU_RUNNERS_DIR when set

# --------------------------------------------------------------------------- programs
# Program names of runners: used to name a portable folder and to tell whether a game is running.
RUNNER_EXES = [
    ("vodka.exe", "VODKA"), ("vodka-launcher.exe", "VODKA"),
    ("larp.exe", "larp"), ("clancy.exe", "Clancy"), ("jaxe.exe", "JAXE"),
    ("minixs.exe", "MiniXS"), ("darner.exe", "Darner"), ("foxhound.exe", "Foxhound"),
    ("victory.exe", "VIctory"), ("victory-amd.exe", "VIctory"), ("vice-tay.exe", "Vice-Tay"),
    ("justcity.exe", "JustCity"), ("kestrel-next.exe", "kestrel-next"), ("leila.exe", "Leila"),
    ("revictory.exe", "ReVIctory"), ("revictory-rdna3.exe", "ReVictory-RDNA3"),
    ("revive-runtime.exe", "ReVive"), ("bandaid.exe", "Bandaid"), ("xsemu.exe", "XSEmu Core"),
    ("whiplash.exe", "Whiplash"), ("kelvaroq.exe", "Kelvaroq"), ("mandy.exe", "Mandy"),
    ("game_scarlett_master.exe", "GTA VI"),
]

# Files that identify a package better than its program name (several forks ship bin\larp.exe).
PACKAGE_MARKERS = [
    ("COPYRIGHT-GIMZZY.txt", "GIMZZY"), ("change-cache.cmd", "GIMZZY"),
    ("Clancy Launcher.exe", "Clancy"), ("jaxe Launcher.cmd", "JAXE"), ("jaxe.ps1", "JAXE"),
    ("controls.example.ini", "Larpcity"), ("launcher.cmd", "larp-amd"),
]

# --------------------------------------------------------------------------- launchers
# Launchers that remember folders the player picked. Every absolute folder path found in these
# files is checked for saves (the formats differ, so they are not parsed field by field).
LAUNCHER_CONFIGS = [
    r"%LOCALAPPDATA%\AmericasLauncher\config.json",       # CnfFolder, CnfCommunityFolder, VodkaRoot, ...
    r"%APPDATA%\VILauncher\settings.json",                 # install folder
    r"%LOCALAPPDATA%\ViceLauncher\*.json",                 # ports folder
    r"%LOCALAPPDATA%\ViceLauncher\*.ini",
    r"%LOCALAPPDATA%\*\XSEmu*\settings.ini",               # runners folder when moved
    r"%LOCALAPPDATA%\XSEmu*\settings.ini",
    r"%APPDATA%\app.skuza.vodka\launcher-config.json",
    r"%APPDATA%\app.vglalala.vodka-rdna\launcher-config.json",
]

# A running launcher (possibly portable): config files relative to its folder.
LAUNCHER_EXES = {
    "americaslauncher.exe": [r"LauncherData\AmericasLauncher\config.json"],
    "xsemulauncher.exe": [r"..\settings.ini", r"settings.ini"],
    "vicelauncher.exe": [r"*.json"],
    "vilauncher.exe": [r"*.json"],
}

# Folders under %LOCALAPPDATA% / %APPDATA% that never hold a runner (keeps the scan quick).
APPDATA_SKIP = {
    "packages", "microsoft", "google", "mozilla", "temp", "npm-cache", "pip", "uv", "jetbrains",
    "docker", "nvidia", "nvidia corporation", "crashdumps", "d3dscache", "comms", "discord",
    "spotify", "connecteddevicesplatform", "tencent", "steam", "epicgameslauncher", "unrealengine",
    "code", "cursor", "electron", "chromium", "bravesoftware", "opera software",
    "programs", "python", "node", "yarn", "pnpm", "go", "cargo", "rustup",
    "elevateddiagnostics", "cef", "squirreltemp", "fontcache", "iconcache", "history",
}
