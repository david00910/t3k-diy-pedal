#!/usr/bin/env python3
"""Check an exported KiCad netlist against the machine-readable netlist in docs/SPEC.md (appendix A).

Usage:
  kicad-cli sch export netlist --format kicadsexpr -o /tmp/new.net hardware/pcb/nam-pedal-diy.kicad_sch
  python3 tools/check_netlist.py /tmp/new.net [--ref tools/ref-4ab84df.net] [--spec docs/SPEC.md]
"""
import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PIN_ALIASES = {'+': '1', '-': '2', 'K': '1', 'A': '2'}
AUTO_NET = re.compile(r'^(Net-\(|unconnected-\()')


def parse_sexpr(text):
    tokens = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', text)
    stack, cur = [], []
    for t in tokens:
        if t == '(':
            stack.append(cur)
            cur = []
        elif t == ')':
            done, cur = cur, stack.pop()
            cur.append(done)
        else:
            cur.append(t[1:-1].replace('\\"', '"') if t.startswith('"') else t)
    return cur[0]


def children(node, name):
    return [c for c in node if isinstance(c, list) and c and c[0] == name]


def child_value(node, name):
    found = children(node, name)
    return found[0][1] if found and len(found[0]) > 1 else None


def load_netlist(path):
    root = parse_sexpr(Path(path).read_text())
    comps = {}
    for comp in children(children(root, 'components')[0], 'comp'):
        props = {child_value(p, 'name').lower(): child_value(p, 'value') for p in children(comp, 'property')}
        comps[child_value(comp, 'ref')] = {'value': child_value(comp, 'value'), 'dnp': 'dnp' in props}
    pins = {}
    nets = {}
    for net in children(children(root, 'nets')[0], 'net'):
        name = child_value(net, 'name').lstrip('/')
        nodes = {(child_value(n, 'ref'), child_value(n, 'pin')) for n in children(net, 'node')}
        nets[name] = nodes
        for ref, pin in nodes:
            pins.setdefault(ref, {})[pin] = name
    return comps, pins, nets


def load_spec(path):
    text = Path(path).read_text()
    appendix = text.split('## A.', 1)[1]
    block = re.search(r'```json\n(.*?)\n```', appendix, re.S).group(1)
    return json.loads(block)


def norm_value(v):
    return (v or '').replace('µ', 'u').replace('μ', 'u').replace(' ', '').lower()


class Checker:
    def __init__(self, spec, comps, pins, nets):
        self.spec, self.comps, self.pins, self.nets = spec, comps, pins, nets
        self.errors = []
        self.spec_to_kicad = {}

    def err(self, msg):
        self.errors.append(msg)

    def bind(self, spec_net, kicad_net, where):
        bound = self.spec_to_kicad.get(spec_net)
        if bound is None:
            owner = next((s for s, k in self.spec_to_kicad.items() if k == kicad_net), None)
            if owner is not None:
                self.err(f'{where}: spec nets {owner} and {spec_net} both land on KiCad net {kicad_net}')
                return
            self.spec_to_kicad[spec_net] = kicad_net
        elif bound != kicad_net:
            self.err(f'{where}: spec net {spec_net} is {bound} elsewhere but {kicad_net} here')

    def check_parts(self):
        parts = self.spec['parts']
        pending = []
        for ref, part in parts.items():
            if ref not in self.comps:
                self.err(f'{ref}: missing from the netlist')
                continue
            actual = self.pins.get(ref, {})
            if 'pins' in part:
                listed = set()
                for pin, spec_net in part['pins'].items():
                    pin = PIN_ALIASES.get(pin, pin)
                    listed.add(pin)
                    if pin not in actual:
                        self.err(f'{ref}.{pin}: pin not in the netlist')
                    else:
                        self.bind(spec_net, actual[pin], f'{ref}.{pin}')
                for pin, net in actual.items():
                    if pin not in listed and len(self.nets[net]) > 1:
                        self.err(f'{ref}.{pin}: not in the spec but connected to {net}')
            else:
                if len(actual) != 2:
                    self.err(f'{ref}: expected 2 pins, netlist has {sorted(actual)}')
                    continue
                pending.append((ref, sorted(part['two']), sorted(actual.values())))

        while pending:
            progress = False
            for item in list(pending):
                ref, want, got = item
                known = [s for s in want if s in self.spec_to_kicad]
                if not known and len(pending) > 1:
                    continue
                pending.remove(item)
                progress = True
                if len(set(got)) == 1 and want[0] != want[1]:
                    self.err(f'{ref}: both pins on {got[0]}, spec wants {want}')
                    continue
                first = known[0] if known else want[0]
                other = want[1] if first == want[0] else want[0]
                k_first = self.spec_to_kicad.get(first, got[0])
                if k_first not in got:
                    self.err(f'{ref}: spec net {first} is {k_first}, but the part sits on {got}')
                    continue
                k_other = got[1] if got[0] == k_first else got[0]
                self.bind(first, k_first, ref)
                self.bind(other, k_other, ref)
            if not progress:
                ref, want, got = pending.pop(0)
                self.bind(want[0], got[0], ref)
                self.bind(want[1], got[1], ref)

    def check_named_nets(self):
        for name in self.spec['named_nets']:
            kicad = self.spec_to_kicad.get(name)
            if kicad is None:
                self.err(f'named net {name}: no spec part pin uses it')
            elif kicad != name:
                self.err(f'named net {name}: KiCad calls it {kicad}')

    def check_unchanged(self, ref_pins, ref_nets):
        for ref in self.spec['unchanged']:
            if ref not in self.comps:
                self.err(f'{ref}: unchanged part missing')
                continue
            new, old = self.pins.get(ref, {}), ref_pins.get(ref, {})
            if set(new) != set(old):
                self.err(f'{ref}: pins {sorted(new)} differ from reference {sorted(old)}')
                continue
            for pin, old_net in old.items():
                new_net = new[pin]
                if AUTO_NET.match(old_net):
                    if self.nets[new_net] != ref_nets[old_net]:
                        self.err(f'{ref}.{pin}: internal net now joins {sorted(self.nets[new_net])}, '
                                 f'reference {sorted(ref_nets[old_net])}')
                elif new_net != old_net:
                    self.err(f'{ref}.{pin}: on {new_net}, reference {old_net}')

    def check_removed(self):
        for ref in self.spec['removed']:
            if ref in self.comps:
                self.err(f'{ref}: should be removed')
        for name in self.spec['forbidden_nets']:
            if name in self.nets:
                self.err(f'net {name}: forbidden but present')
        known = set(self.spec['parts']) | set(self.spec['unchanged']) | set(self.spec['removed'])
        for ref in sorted(set(self.comps) - known):
            self.err(f'{ref}: in the netlist but not in the spec')

    def check_values(self, ref_comps):
        for ref, comp in sorted(self.comps.items()):
            if ref in self.spec['values']:
                want, source = self.spec['values'][ref], 'spec'
            elif ref in ref_comps:
                want, source = ref_comps[ref]['value'], 'reference'
            else:
                self.err(f'{ref}: new part without a value in the spec')
                continue
            if norm_value(comp['value']) != norm_value(want):
                self.err(f'{ref}: value {comp["value"]!r}, {source} {want!r}')
            want_dnp = ref in self.spec.get('dnp', [])
            if comp['dnp'] != want_dnp:
                self.err(f'{ref}: DNP is {comp["dnp"]}, spec {want_dnp}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('netlist')
    ap.add_argument('--ref', default=ROOT / 'tools' / 'ref-4ab84df.net')
    ap.add_argument('--spec', default=ROOT / 'docs' / 'SPEC.md')
    args = ap.parse_args()

    spec = load_spec(args.spec)
    comps, pins, nets = load_netlist(args.netlist)
    ref_comps, ref_pins, ref_nets = load_netlist(args.ref)

    c = Checker(spec, comps, pins, nets)
    c.check_parts()
    c.check_named_nets()
    c.check_unchanged(ref_pins, ref_nets)
    c.check_removed()
    c.check_values(ref_comps)

    for e in c.errors:
        print('FAIL', e)
    print(f'{len(c.errors)} error(s); {len(c.spec_to_kicad)} spec nets mapped, '
          f'{len(spec["parts"])} parts and {len(spec["unchanged"])} unchanged parts checked')
    return 1 if c.errors else 0


if __name__ == '__main__':
    sys.exit(main())
