# Installing the toolchains

You only need the languages you want to race — `python3 harness/prepare.py`
skips any whose tools are missing. The benchmark code itself is
dependency-free; what you install here are the compilers/runtimes, plus
`pytest` for the test harness.

The guiding principle below is **isolation**: install each toolchain under
your home directory with a version manager, so nothing touches the system,
no `sudo` is needed, and versions are pinned and reproducible per project.
There are two ways to do that — a single tool for everything (Option A), or
one manager per language (Option B, which mirrors a setup like SDKMAN for
the JVM).

---

## Option A — one tool for everything (recommended): mise

[mise](https://mise.jdx.dev) (the modern successor to `asdf`) installs and
pins **every** language from the `.tool-versions` file committed in this
repo. Versions activate automatically when you `cd` into the directory and
deactivate when you leave — true per-project isolation.

```bash
# macOS
brew install mise
echo 'eval "$(mise activate zsh)"' >> ~/.zshrc && exec zsh

# from the repo root
mise install                 # installs Java, Python, Node, Go, PHP, .NET, CMake
mise install java python     # …or just the subset you want
```

Then set up the Python dev tooling in an isolated virtualenv and check the
toolchains:

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt      # pytest, isolated to .venv
python harness/prepare.py --check
```

> `asdf` works the same way, but you must add each plugin first
> (`asdf plugin add java`, `asdf plugin add python`, …). The Java and .NET
> version identifiers differ slightly between mise and asdf — adjust
> `.tool-versions` if asdf rejects a value.

---

## Option B — one version manager per language

Use this if you already standardise on specific managers (for example
SDKMAN for the JVM). Each language is independent; install only what you
need.

### Java — JDK 17+ — SDKMAN

```bash
curl -s "https://get.sdkman.io" | bash && source "$HOME/.sdkman/bin/sdkman-init.sh"
sdk install java 21.0.5-tem        # any 17–25 works
```

Gradle is **not** needed globally — `java1/gradlew` downloads Gradle 9.1
(required for Java 25) on first build.

### Python — 3.8+ — pyenv + venv

```bash
brew install pyenv                  # then follow the printed shell-init step
pyenv install 3.12.6
pyenv local 3.12.6                  # pins this directory to 3.12.6
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt # pytest, isolated to .venv
```

The reference digits (`reference/pi_100001.txt`) are committed, so you only
need Python to **run** things. Regenerating them with
`reference/generate.py` needs Python **3.11+** (for `set_int_max_str_digits`).

### Node.js — 18+ — nvm

```bash
curl -o- https://raw.githubusercontent.com/nvm-sh/nvm/v0.40.1/install.sh | bash
exec zsh
nvm install --lts
```

### Go — 1.21+ — mise/asdf or the official tarball

Go is not a SDKMAN candidate. The cleanest isolated route is mise
(`mise use go@1.23`); otherwise grab the official tarball from
<https://go.dev/dl/> into `~/.local`, or `brew install go`.

### .NET SDK — 8.0 — official install script (no sudo)

Installs into `~/.dotnet`, leaving the system untouched:

```bash
curl -sSL https://dot.net/v1/dotnet-install.sh | bash -s -- \
    --channel 8.0 --install-dir "$HOME/.dotnet"
echo 'export PATH="$HOME/.dotnet:$PATH"' >> ~/.zshrc && exec zsh
```

### PHP — 7.3+ — Homebrew or asdf

```bash
brew install php                    # macOS, simplest
# isolated alternative:
asdf plugin add php && asdf install php 8.3.11
```

### C++ — CMake ≥ 3.16 + a C++17 compiler

- **Compiler:** macOS `xcode-select --install` (provides clang as `c++`);
  Debian/Ubuntu `sudo apt install build-essential`.
- **CMake:** `brew install cmake`, or pin it without system install via
  `pipx install cmake`, or `mise use cmake@3.30`.

---

## Verify

```bash
python harness/prepare.py --check
```

This prints, per language, the build and run tools it needs and whether each
is found — so you can confirm your isolated installs are on `PATH` before
running the benchmark.
