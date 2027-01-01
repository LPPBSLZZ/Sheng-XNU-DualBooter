#!/usr/bin/env python3
"""Apply the two Linux portability patches from mccding/UniXNU-xiaomipad6spro to a UniXNU checkout.

1. scripts/unixnu/ipsw.py: decrypt .dmg.aea on Linux with `ipsw fw aea`.
2. kits/VerifiedRoot/tests/check.py: build the test shared library with Linux cc -shared -fPIC.

This is only for the user's own cloud build of the root image on ubuntu-latest.
"""
from __future__ import annotations
import sys
from pathlib import Path

root = Path(sys.argv[1] if len(sys.argv) > 1 else 'UniXNU').resolve()

OLD_AEA = """    if platform.system() != 'Darwin':
        raise Error(f'{path.name} is AEA encrypted; decrypting it needs macOS /usr/bin/aea')"""

NEW_AEA = """    if platform.system() != 'Darwin':
        ipsw = tool('ipsw', 'install blacktop/ipsw Linux binary to decrypt .dmg.aea on Linux')
        log(f'ipsw: decrypting {path.name} on Linux via ipsw fw aea')
        result = subprocess.run([ipsw, 'fw', 'aea', str(path), '--output', str(path.parent)], capture_output=True, text=True)
        if result.returncode or not out.is_file():
            raise Error(f'ipsw fw aea failed for {path.name}: {result.stderr.strip()[-300:]}')
        source = json.loads(path.with_suffix(path.suffix + '.json').read_text())
        record.write_text(json.dumps({'member': source.get('member'), 'aea_sha256': source.get('sha256'),
                                      'size': out.stat().st_size, 'sha256': sha256_file(out)}, indent=2) + '\\n')
        return out"""

OLD_VERIFIED_ROOT = """subprocess.run(['xcrun', 'clang', '-std=c11', '-Wall', '-Wextra', '-Werror', '-dynamiclib',
                '-I', ROOT / 'include', '-I', args.openssl_prefix / 'include', ROOT / 'src/verified_root.c',
                ROOT / 'tests/openssl_provider.c', '-L', args.openssl_prefix / 'lib', '-lcrypto', '-o', library], check=True)"""

NEW_VERIFIED_ROOT = """import platform as _pf
if _pf.system() == 'Linux':
    _cc = '/usr/bin/cc' if Path('/usr/bin/cc').is_file() else 'cc'
    subprocess.run([_cc, '-std=c11', '-Wall', '-Wextra', '-Werror', '-shared', '-fPIC',
                    '-I', ROOT / 'include', '-I', args.openssl_prefix / 'include', ROOT / 'src/verified_root.c',
                    ROOT / 'tests/openssl_provider.c', '-lcrypto', '-o', library], check=True)
else:
    subprocess.run(['xcrun', 'clang', '-std=c11', '-Wall', '-Wextra', '-Werror', '-dynamiclib',
                    '-I', ROOT / 'include', '-I', args.openssl_prefix / 'include', ROOT / 'src/verified_root.c',
                    ROOT / 'tests/openssl_provider.c', '-L', args.openssl_prefix / 'lib', '-lcrypto', '-o', library], check=True)"""

def patch(path: Path, old: str, new: str, marker: str) -> None:
    s = path.read_text(encoding='utf-8')
    if marker in s:
        print(f'already patched: {path}')
        return
    if old not in s:
        raise SystemExit(f'expected source block not found in {path}')
    path.write_text(s.replace(old, new, 1), encoding='utf-8')
    print(f'patched: {path}')

patch(root / 'scripts/unixnu/ipsw.py', OLD_AEA, NEW_AEA, 'on Linux via ipsw fw aea')
patch(root / 'kits/VerifiedRoot/tests/check.py', OLD_VERIFIED_ROOT, NEW_VERIFIED_ROOT, "_pf.system() == 'Linux'")
print('Linux portability patches applied')
