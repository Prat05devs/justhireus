import { existsSync, readdirSync } from "node:fs";
import { homedir } from "node:os";
import { delimiter, dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { execFileSync, spawn, spawnSync } from "node:child_process";
import process from "node:process";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
function versionTuple(executable) {
  try {
    return execFileSync(executable, ["--version"], { encoding: "utf8" })
      .trim()
      .replace(/^v/, "")
      .split(".")
      .map(value => Number(value));
  } catch {
    return [0, 0, 0];
  }
}

function supported(tuple) {
  const [major = 0, minor = 0] = tuple;
  if (major === 20) return minor >= 19;
  if (major === 22) return minor >= 12;
  return major > 22;
}

function compatibleNode() {
  if (supported(versionTuple(process.execPath))) return process.execPath;
  const nvmRoot = join(homedir(), ".nvm", "versions", "node");
  const nvmCandidates = existsSync(nvmRoot)
    ? readdirSync(nvmRoot)
      .map(version => join(nvmRoot, version, "bin", "node"))
      .filter(candidate => existsSync(candidate) && supported(versionTuple(candidate)))
      .sort((left, right) => versionTuple(right).join(".").localeCompare(versionTuple(left).join("."), undefined, { numeric: true }))
    : [];
  const candidates = [
    ...nvmCandidates,
    "/opt/homebrew/bin/node",
    "/opt/homebrew/opt/node/bin/node",
    "/usr/local/bin/node",
  ];
  return candidates.find(candidate => existsSync(candidate) && supported(versionTuple(candidate))) || null;
}

const selectedNode = compatibleNode();
if (!selectedNode) {
  console.error("JustHireUs web mode requires Node 20.19+ or Node 22+. Run `nvm use 22` and try again.");
  process.exit(1);
}
if (resolve(selectedNode) !== resolve(process.execPath)) {
  console.log(`Using compatible Node ${versionTuple(selectedNode).join(".")} for web mode.`);
  const result = spawnSync(selectedNode, [fileURLToPath(import.meta.url), ...process.argv.slice(2)], {
    cwd: root,
    env: { ...process.env, PATH: `${dirname(selectedNode)}${delimiter}${process.env.PATH || ""}` },
    stdio: "inherit",
  });
  process.exit(result.status ?? 1);
}

function pythonExecutable() {
  const candidates = process.platform === "win32"
    ? [join(root, "backend", ".venv", "Scripts", "python.exe"), "python"]
    : [join(root, "backend", ".venv", "bin", "python"), "python3"];
  return candidates.find(candidate => candidate === "python" || candidate === "python3" || existsSync(candidate));
}

const python = pythonExecutable();
if (!python) {
  console.error("Python environment not found. From backend/, run `uv sync --dev`, then try again.");
  process.exit(1);
}

const appData = join(root, ".jhu-data");
const backend = spawn(python, ["main.py", "--no-services"], {
  cwd: join(root, "backend"),
  env: { ...process.env, JHU_APP_DATA_DIR: appData },
  stdio: ["ignore", "pipe", "pipe"],
});

let token = "";
let port = "";
let stdoutBuffer = "";
let vite = null;
let stopping = false;

function stop(exitCode = 0) {
  if (stopping) return;
  stopping = true;
  if (vite && !vite.killed) vite.kill("SIGTERM");
  if (!backend.killed) backend.kill("SIGTERM");
  const timer = setTimeout(() => process.exit(exitCode), 800);
  timer.unref();
}

function startVite() {
  if (vite || !token || !port) return;
  const viteBin = process.platform === "win32"
    ? join(root, "node_modules", ".bin", "vite.cmd")
    : join(root, "node_modules", ".bin", "vite");
  if (!existsSync(viteBin)) {
    console.error("Frontend dependencies are missing. Run `npm install` and try again.");
    stop(1);
    return;
  }
  console.log("");
  console.log("JustHireUs local website is starting.");
  console.log("Open: http://127.0.0.1:1420");
  console.log("Press Ctrl+C to stop both the website and its local backend.");
  console.log("");
  vite = spawn(viteBin, ["--host", "127.0.0.1"], {
    cwd: root,
    env: {
      ...process.env,
      VITE_JHU_BACKEND_PORT: port,
      VITE_JHU_BACKEND_TOKEN: token,
    },
    stdio: "inherit",
  });
  vite.on("exit", code => stop(code || 0));
}

backend.stdout.on("data", chunk => {
  stdoutBuffer += chunk.toString();
  const lines = stdoutBuffer.split(/\r?\n/);
  stdoutBuffer = lines.pop() || "";
  for (const line of lines) {
    if (line.startsWith("JHU_TOKEN=")) token = line.slice("JHU_TOKEN=".length).trim();
    else if (line.startsWith("PORT:")) port = line.slice("PORT:".length).trim();
    else if (line.trim()) process.stdout.write(`[backend] ${line}\n`);
  }
  startVite();
});
backend.stderr.on("data", chunk => process.stderr.write(`[backend] ${chunk}`));
backend.on("error", error => {
  console.error(`Could not start the Python backend: ${error.message}`);
  stop(1);
});
backend.on("exit", code => {
  if (!stopping) {
    console.error(`The local backend stopped${code ? ` with code ${code}` : ""}.`);
    stop(code || 1);
  }
});

process.on("SIGINT", () => stop(0));
process.on("SIGTERM", () => stop(0));
