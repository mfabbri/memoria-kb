#!/usr/bin/env python3
"""Bound text returned to Codex; command exit status is preserved. No shell/retry."""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path


def emit(stream, size, limit):
    if size <= limit:
        stream.seek(0)
        data = stream.read()
        print(data.decode('utf-8',errors='replace'),end='' if data.endswith(b'\n') or not data else '\n')
        return
    head = limit // 2
    tail = limit - head
    stream.seek(0)
    a = stream.read(head)
    stream.seek(-tail,2)
    b = stream.read(tail)
    print(a.decode('utf-8',errors='replace'))
    print(f'[TRUNCATED: {size-limit} bytes omitted; total={size}; inspect targeted range or artifact]')
    print(b.decode('utf-8',errors='replace'),end='' if b.endswith(b'\n') else '\n')


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--max-bytes',type=int,default=4096)
    sub=p.add_subparsers(dest='mode',required=True)
    r=sub.add_parser('read');r.add_argument('file',type=Path);r.add_argument('--start',type=int,default=1);r.add_argument('--lines',type=int,default=80)
    r=sub.add_parser('run');r.add_argument('command',nargs=argparse.REMAINDER)
    a=p.parse_args(argv)
    try:
        if not 256<=a.max_bytes<=65536:raise ValueError('max-bytes must be 256..65536')
        with tempfile.TemporaryFile() as output:
            if a.mode=='read':
                if a.start<1 or not 1<=a.lines<=500:raise ValueError('invalid range; lines must be 1..500')
                end=a.start+a.lines-1
                with a.file.open('rb') as f:
                    for n,line in enumerate(f,1):
                        if n>end:break
                        if n>=a.start:output.write(str(n).encode()+b': '+line)
                code=0
            else:
                cmd=a.command[1:] if a.command[:1]==['--'] else a.command
                if not cmd:raise ValueError('command required after --')
                # Refuse Windows batch shims; caller may run the actual executable explicitly.
                import shutil
                exe=shutil.which(cmd[0]) or cmd[0]
                if Path(exe).suffix.lower() in ('.bat','.cmd'):raise ValueError('batch shim unsupported; use executable directly')
                code=subprocess.run(cmd,stdout=output,stderr=subprocess.STDOUT,stdin=subprocess.DEVNULL,shell=False,check=False).returncode
            size=output.tell();emit(output,size,a.max_bytes)
            if a.mode=='run':print(f'[exit={code}; bytes={size}]')
            return code if code>=0 else 128-code
    except (OSError,ValueError) as e:
        print(f'BOUNDED ERROR: {e}',file=sys.stderr);return 2
    except KeyboardInterrupt:return 130

if __name__=='__main__':raise SystemExit(main())
