const fs = require('fs');
const path = require('path');
const { spawn, spawnSync } = require('child_process');

const nextArgs = process.argv.slice(2);
const workingDir = process.cwd();
const candidateDrives = ['X:', 'Y:', 'Z:', 'W:', 'V:', 'U:', 'T:', 'S:', 'R:', 'Q:', 'P:'];

let mappedDrive = null;
let cleanedUp = false;
let nextBin = path.join(workingDir, 'node_modules', 'next', 'dist', 'bin', 'next');

function hasNonAsciiPath(value) {
  return /[^\u0000-\u007f]/.test(value);
}

function runSubst(args, options = {}) {
  return spawnSync('subst', args, {
    encoding: 'utf8',
    stdio: 'pipe',
    windowsHide: true,
    ...options
  });
}

function mapFrontendDirToAsciiDrive(targetDir) {
  for (const drive of candidateDrives) {
    if (fs.existsSync(`${drive}\\`)) {
      continue;
    }

    const result = runSubst([drive, targetDir]);
    if (result.status === 0) {
      return drive;
    }
  }

  return null;
}

function cleanupDriveMapping() {
  if (!mappedDrive || cleanedUp) {
    return;
  }

  cleanedUp = true;
  runSubst([mappedDrive, '/d'], {
    stdio: 'ignore'
  });
}

let runCwd = workingDir;

if (process.platform === 'win32' && hasNonAsciiPath(workingDir)) {
  const workspaceRoot = path.dirname(workingDir);
  const frontendDirName = path.basename(workingDir);

  mappedDrive = mapFrontendDirToAsciiDrive(workspaceRoot);

  if (!mappedDrive) {
    console.error(
      'Unable to reserve a temporary drive letter for the frontend workspace. ' +
        'Please close unused mapped drives and try again.'
    );
    process.exit(1);
  }

  runCwd = path.join(`${mappedDrive}\\`, frontendDirName);
  nextBin = path.join(runCwd, 'node_modules', 'next', 'dist', 'bin', 'next');
  console.log(
    `Detected a non-ASCII frontend path on Windows. Running Next from ${runCwd} to avoid native binding crashes.`
  );
}

process.on('exit', cleanupDriveMapping);

const child = spawn(process.execPath, [nextBin, ...nextArgs], {
  cwd: runCwd,
  env: {
    ...process.env,
    EKG_FRONTEND_SUBST: mappedDrive ? '1' : '0'
  },
  stdio: 'inherit',
  windowsHide: false
});

function forwardSignal(signal) {
  if (!child.killed) {
    child.kill(signal);
  }
}

process.on('SIGINT', () => forwardSignal('SIGINT'));
process.on('SIGTERM', () => forwardSignal('SIGTERM'));
process.on('SIGBREAK', () => forwardSignal('SIGBREAK'));

child.on('error', (error) => {
  console.error(error);
  cleanupDriveMapping();
  process.exit(1);
});

child.on('exit', (code, signal) => {
  cleanupDriveMapping();

  if (signal) {
    process.kill(process.pid, signal);
    return;
  }

  process.exit(code ?? 1);
});
