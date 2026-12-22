/** @jest-environment node */

// GHSA-wp8c-jm64-5g84: parse5 >=7.0.0 <8.1.1 can be made to fail on a lone low surrogate.
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const webRoot = path.join(__dirname, '..');
const OVERRIDE = 'parse5@>=7.0.0 <8.1.1';

const jsdomDir = () => {
  const environmentDir = path.dirname(require.resolve('jest-environment-jsdom/package.json', { paths: [webRoot] }));
  return path.dirname(require.resolve('jsdom/package.json', { paths: [environmentDir] }));
};

const parse5VersionSeenBy = (consumerDir) => {
  const parse5Entry = require.resolve('parse5', { paths: [consumerDir] });
  const packageDir = parse5Entry.slice(0, parse5Entry.lastIndexOf(`${path.sep}dist${path.sep}`));
  return JSON.parse(fs.readFileSync(path.join(packageDir, 'package.json'), 'utf8')).version;
};

const atLeast = (version, minimum) => {
  const a = version.split('.').map(Number);
  const b = minimum.split('.').map(Number);
  for (let i = 0; i < 3; i += 1) {
    if (a[i] !== b[i]) return a[i] > b[i];
  }
  return true;
};

describe('parse5 advisory GHSA-wp8c-jm64-5g84', () => {
  it('pins every vulnerable parse5 range to the patched release', () => {
    const packageJson = JSON.parse(fs.readFileSync(path.join(webRoot, 'package.json'), 'utf8'));
    expect(packageJson.pnpm.overrides[OVERRIDE]).toBe('8.1.1');
    expect(packageJson.pnpm.auditConfig.ignoreGhsas).not.toContain('GHSA-wp8c-jm64-5g84');
  });

  it('keeps no vulnerable parse5 version in the lockfile', () => {
    const lock = fs.readFileSync(path.join(webRoot, 'pnpm-lock.yaml'), 'utf8');
    const versions = [...lock.matchAll(/^ {2}parse5@(\d+\.\d+\.\d+):/gm)].map((m) => m[1]);
    expect(versions.length).toBeGreaterThan(0);
    for (const version of versions) {
      expect(atLeast(version, '8.1.1')).toBe(true);
    }
  });

  it('resolves the patched parse5 for the jsdom used by the test environment', () => {
    expect(atLeast(parse5VersionSeenBy(jsdomDir()), '8.1.1')).toBe(true);
  });

  it('still parses documents containing lone surrogates through jsdom', () => {
    // jsdom is loaded by plain Node here because jest's sandbox cannot require an ES module.
    const script = `
      const { JSDOM } = require(process.argv[1]);
      const html = '<p>a' + String.fromCharCode(0xdc00) + 'b' + String.fromCharCode(0xd800) + 'c</p>';
      const { window } = new JSDOM(html);
      process.stdout.write(window.document.querySelector('p') ? 'parsed' : 'missing');
      window.close();
    `;
    const result = spawnSync(process.execPath, ['-e', script, jsdomDir()], { encoding: 'utf8', timeout: 20000 });
    expect(result.stderr).not.toMatch(/Error/);
    expect(result.stdout).toBe('parsed');
  });
});
