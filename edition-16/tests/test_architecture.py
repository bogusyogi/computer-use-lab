"""Static tripwires for this reference pack. These cannot prove absence of I/O."""
import ast
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULES = ('policy', 'invariants', 'driver_guards', 'stream_guards', 'continuity', 'evidence', 'map_rules')
ALLOWED = {'collections', 'dataclasses', 'enum', 'json', 'threading', 'unicodedata'}
LOCAL_ONLY = {'hwnd', 'dll', 'monitor', 'native_handle', 'platform_handle', 'raw_pointer', 'keycode'}


def violations(source):
    errors=set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node,(ast.Await, ast.AsyncFor, ast.AsyncWith)):
            errors.add('suspension')
        if isinstance(node,ast.Import):
            if any(a.name not in ALLOWED for a in node.names):
                errors.add('dependency')
        if isinstance(node,ast.ImportFrom) and (node.level or node.module not in ALLOWED):
            errors.add('dependency')
        if isinstance(node,ast.Call):
            name=getattr(node.func,'id',getattr(node.func,'attr',None))
            if name in {'exec','eval','__import__','import_module','open','sleep','run_until_complete'}:
                errors.add('direct_call')
    return errors


def fields(value):
    if isinstance(value,list):
        for child in value:
            yield from fields(child)
    if isinstance(value,dict):
        yield from value.get('properties',{})
        for child in value.values():
            yield from fields(child)


class ArchitectureTests(unittest.TestCase):
    def test_reference_boundary(self):
        for mod in MODULES:
            source=(ROOT/'tests'/(mod+'.py')).read_text(encoding='utf8')
            self.assertEqual(violations(source),set(),mod)

    def test_schema_field_names(self):
        for path in ('Core.schema.json','DriverDetail.schema.json'):
            doc=json.loads((ROOT/'examples'/path).read_text(encoding='utf8'))
            self.assertTrue(set(fields(doc)))
            self.assertFalse({k.casefold() for k in fields(doc)} & LOCAL_ONLY)

    def test_static_negative_controls(self):
        mutants=[('async def admit():\n    await device()', 'suspension'),
                 ('async def check():\n    async for i in items: pass','suspension'),
                 ('async def bind():\n    async with manager: pass','suspension'),
                 ('from ctypes import CDLL','dependency'),
                 ('import json, vllm as model','dependency'),
                 ('def choose():\n    time.sleep(1)','direct_call')]
        for source, kind in mutants:
            self.assertIn(kind,violations(source))
        schema={'oneOf':[{'properties':{'hwnd':{'type':'integer'}}}]}
        self.assertEqual(set(fields(schema)) & LOCAL_ONLY, {'hwnd'})
    
