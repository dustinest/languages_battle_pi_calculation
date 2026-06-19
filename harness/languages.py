"""Registry of language implementations: how to build and run each one."""
import os
import platform
import shutil
import subprocess
import sys

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IS_WINDOWS = platform.system() == "Windows"
EXE = ".exe" if IS_WINDOWS else ""
GRADLEW = os.path.join(REPO_ROOT, "java1",
                       "gradlew.bat" if IS_WINDOWS else "gradlew")
REFERENCE_PATH = os.path.join(REPO_ROOT, "reference", "pi_100001.txt")


def _cpp_binary():
    # single-config generators put it in build/, multi-config (MSVC) in build/Release/
    for candidate in (
        os.path.join(REPO_ROOT, "cplusplus_1", "build", "pi_calculator" + EXE),
        os.path.join(REPO_ROOT, "cplusplus_1", "build", "Release", "pi_calculator.exe"),
    ):
        if os.path.exists(candidate):
            return candidate
    return os.path.join(REPO_ROOT, "cplusplus_1", "build", "pi_calculator" + EXE)


def _cpp_artifact():
    path = _cpp_binary()
    return path if os.path.exists(path) else None


def _java_jar():
    return os.path.join(REPO_ROOT, "java1", "build", "libs",
                        "PiCalculatorJava1-1.0-SNAPSHOT.jar")


def _csharp_dll():
    return os.path.join(REPO_ROOT, "c_sharp_1", "bin", "Release", "net8.0",
                        "PiCalculator.dll")


def _go_binary():
    return os.path.join(REPO_ROOT, "golang1", "bin", "pi_calculation" + EXE)


# Each language entry also declares the tools needed to BUILD it and to RUN
# it (used by prepare.py). A tool spec is either a single name or a tuple of
# interchangeable alternatives (the first one found on PATH wins). "artifact"
# returns the path of the compiled output, or None for interpreted languages
# that have nothing to compile.
LANGUAGES = [
    {
        "name": "cpp",
        "required_tool": "cmake",
        "build_tools": ["cmake", ("c++", "clang++", "g++", "cl")],
        "run_tools": [],
        "artifact": lambda: _cpp_binary(),
        "build": [
            ["cmake", "-S", "cplusplus_1", "-B", "cplusplus_1/build",
             "-DCMAKE_BUILD_TYPE=Release"],
            ["cmake", "--build", "cplusplus_1/build", "--config", "Release"],
        ],
        "command": lambda: [_cpp_binary()],
    },
    {
        "name": "csharp",
        "required_tool": "dotnet",
        "build_tools": ["dotnet"],
        "run_tools": ["dotnet"],
        "artifact": _csharp_dll,
        "build": [["dotnet", "build", "c_sharp_1/PiCalculator.csproj",
                   "-c", "Release"]],
        "command": lambda: ["dotnet", _csharp_dll()],
    },
    {
        "name": "java",
        "required_tool": "java",
        "build_tools": ["java"],  # gradle ships via the in-repo wrapper
        "run_tools": ["java"],
        "artifact": _java_jar,
        "build": [[GRADLEW, "-p", "java1", "jar"]],
        "command": lambda: ["java", "-jar", _java_jar()],
    },
    {
        "name": "node",
        "required_tool": "node",
        "build_tools": [],
        "run_tools": ["node"],
        "artifact": None,
        "build": [],
        "command": lambda: ["node", os.path.join(
            REPO_ROOT, "node1", "pi_calculator.js")],
    },
    {
        "name": "php",
        "required_tool": "php",
        "build_tools": [],
        "run_tools": ["php"],
        "artifact": None,
        "build": [],
        "command": lambda: ["php", os.path.join(
            REPO_ROOT, "php_1", "pi_calculator.php")],
    },
    {
        "name": "go",
        "required_tool": "go",
        "build_tools": ["go"],
        "run_tools": [],
        "artifact": _go_binary,
        # -C requires Go 1.20+; builds inside the golang1 module
        "build": [["go", "build", "-C", "golang1", "-o",
                   os.path.join("bin", "pi_calculation" + EXE), "."]],
        "command": lambda: [_go_binary()],
    },
    {
        "name": "python",
        "required_tool": None,  # we are already running Python
        "build_tools": [],
        "run_tools": [],  # runs in the interpreter that launched this script
        "artifact": None,
        "build": [],
        "command": lambda: [sys.executable, os.path.join(
            REPO_ROOT, "python1", "pi_calculator.py")],
    },
]

_built = set()


def is_available(lang):
    if lang["required_tool"] is None:
        return True
    return shutil.which(lang["required_tool"]) is not None


def resolve_tool(spec):
    """Resolve a tool spec to the executable found on PATH, or None.

    A spec is a single name ("go") or a tuple of interchangeable
    alternatives (("c++", "clang++", "g++", "cl")); the first hit wins.
    """
    names = (spec,) if isinstance(spec, str) else tuple(spec)
    for name in names:
        if shutil.which(name):
            return name
    return None


def tool_label(spec):
    """Human-readable name for a tool spec ("c++/clang++/g++/cl")."""
    return spec if isinstance(spec, str) else "/".join(spec)


def artifact_exists(lang):
    """True if the language's compiled output is already present on disk."""
    artifact = lang.get("artifact")
    if artifact is None:
        return False
    path = artifact()
    return path is not None and os.path.exists(path)


def ensure_built(lang):
    """Build a language's binary once per process; raise with stderr on failure."""
    if lang["name"] in _built:
        return
    for cmd in lang["build"]:
        proc = subprocess.run(cmd, cwd=REPO_ROOT, capture_output=True, text=True)
        if proc.returncode != 0:
            raise RuntimeError("%s build failed (%s):\n%s\n%s" % (
                lang["name"], " ".join(cmd), proc.stdout, proc.stderr))
    _built.add(lang["name"])
