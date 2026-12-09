import { spawn } from "node:child_process";
import { existsSync, readdirSync, readFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..");
const backend = path.join(root, "backend");
const apiHealth = "http://127.0.0.1:8000/health";

function readEnv(file) {
  if (!existsSync(file)) return {};
  return Object.fromEntries(
    readFileSync(file, "utf8")
      .split(/\r?\n/)
      .flatMap((line) => {
        const match = line.match(/^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*(.*?)\s*$/);
        if (!match) return [];
        let value = match[2];
        if ((value.startsWith('"') && value.endsWith('"')) || (value.startsWith("'") && value.endsWith("'"))) {
          value = value.slice(1, -1);
        }
        return [[match[1], value]];
      }),
  );
}

function pythonCommand() {
  const candidates = [
    process.env.PYTHON,
    path.join(backend, ".venv", "Scripts", "python.exe"),
    path.join(backend, ".venv", "bin", "python"),
  ].filter(Boolean);

  if (process.platform === "win32" && process.env.LOCALAPPDATA) {
    const installRoot = path.join(process.env.LOCALAPPDATA, "Python");
    if (existsSync(installRoot)) {
      for (const dir of readdirSync(installRoot)) {
        candidates.push(path.join(installRoot, dir, "python.exe"));
      }
    }
  }

  for (const candidate of candidates) {
    if (existsSync(candidate)) return [candidate, []];
  }
  return [process.platform === "win32" ? "py" : "python3", process.platform === "win32" ? ["-3"] : []];
}

async function apiAlreadyRunning() {
  try {
    const response = await fetch(apiHealth, { signal: AbortSignal.timeout(1000) });
    return response.ok;
  } catch {
    return false;
  }
}

const children = [];
function stopChildren() {
  for (const child of children) {
    if (!child.killed) child.kill();
  }
}

process.on("SIGINT", () => {
  stopChildren();
  process.exit(0);
});
process.on("SIGTERM", () => {
  stopChildren();
  process.exit(0);
});

if (!(await apiAlreadyRunning())) {
  const [python, prefixArgs] = pythonCommand();
  const backendProcess = spawn(
    python,
    [...prefixArgs, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8000"],
    {
      cwd: backend,
      env: { ...readEnv(path.join(backend, ".env")), ...process.env },
      stdio: "inherit",
    },
  );
  children.push(backendProcess);
  backendProcess.on("error", (error) => {
    console.error(`Could not start the API server: ${error.message}`);
    stopChildren();
    process.exitCode = 1;
  });
  backendProcess.on("exit", (code) => {
    if (code && code !== 0) {
      console.error(`The API server exited with code ${code}.`);
      stopChildren();
      process.exitCode = code;
    }
  });
}

const vite = spawn(process.execPath, [path.join(root, "node_modules", "vite", "bin", "vite.js")], {
  cwd: root,
  env: process.env,
  stdio: "inherit",
});
children.push(vite);
vite.on("error", (error) => {
  console.error(`Could not start the frontend: ${error.message}`);
  stopChildren();
  process.exitCode = 1;
});
vite.on("exit", (code) => {
  stopChildren();
  process.exitCode = code ?? 0;
});
