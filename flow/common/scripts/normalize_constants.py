#!/usr/bin/env python3
"""Export synthesis supply nets as logical constants for APR tie insertion."""
import argparse
import hashlib
import json
from pathlib import Path
import re


def normalize(source, destination, report):
    declarations=[]

    def logical_constant(match):
        bit,width,names=match.groups()
        value="1'b"+bit
        if width:
            bounds=re.fullmatch(r'\[\s*(-?\d+)\s*:\s*(-?\d+)\s*\]',width)
            if bounds is None:
                raise ValueError('Unsupported supply range '+width)
            bits=abs(int(bounds[1])-int(bounds[2]))+1
            value=str(bits)+"'b"+bit*bits
        declarations.append(match[0])
        assignments=''.join('  assign '+name.strip()+' = '+value+';\n' for name in names.split(','))
        return 'wire '+(width+' ' if width else '')+names+';\n'+assignments

    text=re.sub(r'\bsupply([01])\s*(\[[^\]]+\])?\s*([^;]+);',logical_constant,source.read_text())
    destination.write_text(text)
    report.write_text(json.dumps(dict(normalized_supply_declarations=declarations,
        source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        handoff_sha256=hashlib.sha256(destination.read_bytes()).hexdigest()),indent=2)+'\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('destination',type=Path)
    parser.add_argument('report',type=Path)
    args=parser.parse_args()
    normalize(args.source,args.destination,args.report)
