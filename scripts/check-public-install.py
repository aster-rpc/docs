"""Exercise the published packages using the versions and code in the manual."""
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

manual = Path(__file__).resolve().parents[1] / "src/content/docs/docs"
quickstart = (manual / "quickstart/python.mdx").read_text()
rust = (manual / "quickstart/rust.mdx").read_text()
version = re.search(r"pip install aster-rpc==([0-9.]+)", quickstart)[1]
if f"npm install @aster-rpc/aster@{version}" not in quickstart:
    raise SystemExit("Python and TypeScript release pins differ")


def blocks(page, language):
    return re.findall(r"```" + language + r"\n(.*?)```", page, re.S)


def run(*args):
    subprocess.run(args, cwd=work, env=env, check=True, timeout=420)


with tempfile.TemporaryDirectory() as name:
    work = Path(name)
    env = dict(PATH=os.environ["PATH"], HOME=name, CARGO_HOME=str(work / "cargo"),
               RUSTUP_HOME=str(Path(os.environ.get("RUSTUP_HOME", Path.home() / ".rustup"))),
               PIP_CONFIG_FILE=os.devnull, NPM_CONFIG_USERCONFIG=os.devnull)
    run(sys.executable, "-m", "venv", "venv")
    run("venv/bin/python", "-m", "pip", "install", "--only-binary=:all:", f"aster-rpc=={version}")
    example = blocks((manual / "bindings/python/index.mdx").read_text(), "python")[0]
    (work / "example.py").write_text(example)
    run("venv/bin/python", "example.py")

    (work / "package.json").write_text('{"name":"sdk-check","type":"module","private":true}')
    run("npm", "install", "--no-audit", "--no-fund", f"@aster-rpc/aster@{version}", "typescript@5", "@types/node")
    run("node", "--input-type=module", "-e", "import {AsterServer} from '@aster-rpc/aster'; if (!AsterServer) throw Error()")
    for filename, snippet in zip(("service", "producer", "consumer"), blocks(quickstart, "typescript"), strict=True):
        (work / (filename + ".ts")).write_text(snippet)
    settings = (manual / "guides/typescript-build-setup.mdx").read_text()
    (work / "tsconfig.json").write_text(blocks(settings, "json")[0])
    run("./node_modules/.bin/aster-gen")
    run("./node_modules/.bin/tsc")

    (work / "src").mkdir()
    (work / "Cargo.toml").write_text('[package]\nname="aster-hello"\nversion="0.1.0"\nedition="2024"\n' + blocks(rust, "toml")[0])
    build, main = blocks(rust, "rust")[:2]
    (work / "build.rs").write_text(build)
    (work / "src/main.rs").write_text(main)
    run("cargo", "run", "--quiet")
