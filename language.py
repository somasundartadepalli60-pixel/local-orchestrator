"""Bounded lexer and parser for block-style infrastructure declarations."""
import re
import json
from dataclasses import dataclass

TOKEN = re.compile(r'(?P<space>\s+)|(?P<comment>\#[^\n]*)|(?P<string>"(?:[^"\\\n]|\\.)*")|(?P<number>[0-9]+)|(?P<name>[A-Za-z_][A-Za-z0-9_-]*)|(?P<symbol>[{}=.,\[\]])')

@dataclass(frozen=True)
class Token:
    kind: str
    value: str
    offset: int


def lex(source):
    if not isinstance(source, str) or len(source) > 65536:
        raise ValueError('Invalid source size')
    pos = 0
    tokens = []
    while pos < len(source):
        match = TOKEN.match(source, pos)
        if not match:
            raise ValueError(f'Unexpected character at offset {pos}')
        if match.lastgroup not in ('space', 'comment'):
            tokens.append(Token(match.lastgroup, match.group(), pos))
        pos = match.end()
    tokens.append(Token('end', '', pos))
    return tokens


class Parser:
    def __init__(self, source):
        self.tokens = lex(source)
        self.index = 0

    def take(self, kind=None, value=None):
        token = self.tokens[self.index]
        if (kind and token.kind != kind) or (value and token.value != value):
            raise ValueError(f'Expected {value or kind} at offset {token.offset}')
        if token.kind == 'end':
            raise ValueError('Unexpected end of source')
        self.index += 1
        return token.value

    def peek(self):
        return self.tokens[self.index].value

    def scalar(self):
        token = self.tokens[self.index]
        if token.kind == 'string':
            return json.loads(self.take('string'))
        if token.kind == 'number':
            raw = self.take('number')
            if len(raw) > 6:
                raise ValueError('Number exceeds limit')
            return int(raw)
        name = self.take('name')
        if name in ('true', 'false'):
            return name == 'true'
        self.take(value='.')
        return ('ref', name, self.take('name'))

    def value(self):
        if self.peek() != '[':
            return self.scalar()
        self.take(value='[')
        values = []
        while self.peek() != ']':
            values.append(self.scalar())
            if self.peek() != ']':
                self.take(value=',')
        self.take(value=']')
        return values

    def parse(self):
        blocks = []
        while self.tokens[self.index].kind != 'end':
            kind = self.take('name')
            name = json.loads(self.take('string'))
            self.take(value='{')
            properties = {}
            while self.peek() != '}':
                key = self.take('name')
                if key in properties:
                    raise ValueError('Duplicate property: ' + key)
                self.take(value='=')
                properties[key] = self.value()
            self.take(value='}')
            blocks.append((kind, name, properties))
        return blocks


def translate(source):
    """Translate a deliberately limited block grammar to the existing IR input."""
    blocks = Parser(source).parse()
    kinds = {name: kind for kind, name, _ in blocks}
    lines = []
    for kind, name, props in blocks:
        if kind not in {'network', 'microvm', 'container', 'storage', 'server'}:
            raise ValueError('Unsupported block kind: ' + kind)
        if not re.fullmatch(r'[A-Za-z][A-Za-z0-9_-]{0,63}', name):
            raise ValueError('Invalid resource name')
        if set(props) - {'cpu', 'ram', 'cidr', 'depends_on', 'network'}:
            raise ValueError('Unsupported block property')
        parts = [kind, name]
        deps = props.get('depends_on', [])
        if not isinstance(deps, list):
            raise ValueError('depends_on must be a list')
        if 'network' in props:
            ref = props['network']
            if not isinstance(ref, tuple) or ref[1] != 'network':
                raise ValueError('network must reference a network')
            deps = deps + [ref]
        for ref in deps:
            if not isinstance(ref, tuple) or kinds.get(ref[2]) != ref[1]:
                raise ValueError('Invalid resource reference')
        if deps:
            parts.append('depends=' + ','.join(dict.fromkeys(ref[2] for ref in deps)))
        for key in ('cpu', 'ram', 'cidr'):
            if key in props:
                value = props[key]
                if key == 'cidr':
                    from ipaddress import ip_network
                    value = str(ip_network(value))
                elif type(value) is not int:
                    raise ValueError('Expected integer: ' + key)
                parts.append(f'{key}={value}')
        lines.append(' '.join(parts))
    return '\n'.join(lines)
