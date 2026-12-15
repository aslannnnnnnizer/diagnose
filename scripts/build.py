"""Bootstrap into .toolchain, never install global node packages."""
import os
import platform
import subprocess
import shutil
from pathlib import Path

os.chdir(Path(__file__).resolve().parents[1])
win = os.name=="nt"
if platform.machine().lower() not in ("x86_64","amd64") or platform.system() not in ("Windows","Linux"):
    raise SystemExit("This bootstrap supports x64 Windows and Linux.")
package = "node-win-x64" if win else "node-linux-x64"
toolchain = Path(".toolchain/node_modules").resolve()
node = toolchain/package/"bin"/("node.exe" if win else "node")
pnpm = toolchain/"pnpm/bin/pnpm.cjs"
if not node.is_file() or not pnpm.is_file():
    subprocess.run([shutil.which("npm.cmd" if win else "npm") or "npm","install","--prefix",".toolchain",
                    "--ignore-scripts","--no-fund","--no-audit",package+"@24.22.3","pnpm@11.28.5"],check=True)
os.environ["PATH"] = str(node.parent)+os.pathsep+os.environ["PATH"]
for cmd,expected in (([node],"v24.22.3"),([node,pnpm],"11.28.5")):
    if subprocess.check_output([*cmd,"--version"],text=True).strip()!=expected:
        raise SystemExit("Unexpected local toolchain version")
subprocess.run([node,pnpm,"install","--frozen-lockfile"],check=True)
subprocess.run([node,"scripts/build.mjs"],check=True)
