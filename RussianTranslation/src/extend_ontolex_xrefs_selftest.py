"""Offline regression for PWG record ownership in the W1.8 sidecar."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class SidecarTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.pwg = self.root / 'csl-orig/v02/pwg/pwg.txt'
        self.pwg.parent.mkdir(parents=True)
        self.pwg.write_text(
            '<L>10.1<pc>1<k1>demo<k2>demo\n<ab>s.</ab> {#other#}\n<LEND>\n'
            '<L>20<pc>2<k1>solo<k2>solo\n<ab>s.</ab> {#word#}\n<LEND>\n',
            encoding='utf-8')
        self.base = self.root / 'base.ttl'
        self.base.write_text(''.join(
            f'<https://example.org/entry/{eid}/de> a ontolex:LexicalEntry ;\n'
            '  dct:language "de" .\n' for eid in ('demo', 'demo-2', 'solo')
        ), encoding='utf-8')
        self.out = self.root / 'out.ttl'
        self.cmd = [sys.executable, '-B', str(Path(__file__).with_name('extend_ontolex_xrefs.py')),
                    '--base-ttl', str(self.base), '--base-iri', 'https://example.org/',
                    '--out', str(self.out)]
        self.env = dict(os.environ, CSL_SIBLING_ROOT=str(self.root))

    def owners(self, *ids):
        path = self.root / 'owners.json'
        path.write_text(json.dumps({
            'base_sha256': hashlib.sha256(self.base.read_bytes()).hexdigest(),
            'pwg_sha256': hashlib.sha256(self.pwg.read_bytes()).hexdigest(),
            'records': [{'k1': 'demo', 'L': '10.1', 'entry': eid} for eid in ids],
        }), encoding='utf-8')
        self.cmd.extend(['--owners', str(path)])

    def triples(self):
        subprocess.run(self.cmd, env=self.env, check=True, stdout=subprocess.PIPE)
        return [line for line in self.out.read_text(encoding='utf-8').splitlines()
                if line.startswith('<')]

    def test_ambiguous_and_unique(self):
        self.assertEqual(self.triples(), [
            '<https://example.org/entry/solo/de> pwglex:seeAlso <https://example.org/lemma/word> .'])
        held = json.loads(Path(str(self.out) + '.unresolved.jsonl').read_text(encoding='utf-8'))
        self.assertEqual((held['L'], held['target']), ('10.1', 'other'))

    def test_exact_record(self):
        self.owners('demo-2')
        self.assertEqual(self.triples(), [
            '<https://example.org/entry/demo-2/de> pwglex:seeAlso <https://example.org/lemma/other> .',
            '<https://example.org/entry/solo/de> pwglex:seeAlso <https://example.org/lemma/word> .'])

    def test_conflicting_records(self):
        self.owners('demo', 'demo-2')
        self.assertEqual(len(self.triples()), 1)

    def test_other_record_cannot_use_unique_fallback(self):
        self.owners()
        path = self.root / 'owners.json'
        data = json.loads(path.read_text(encoding='utf-8'))
        data['records'].append({'k1': 'solo', 'L': '21', 'entry': 'solo'})
        path.write_text(json.dumps(data), encoding='utf-8')
        self.assertEqual(self.triples(), [])

    def test_changed_pwg(self):
        self.owners('demo')
        self.pwg.write_bytes(self.pwg.read_bytes() + b'\n')
        result = subprocess.run(self.cmd, env=self.env, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'pwg_sha256', result.stderr)
        self.assertFalse(self.out.exists())

    def test_wrong_key(self):
        self.owners('solo')
        result = subprocess.run(self.cmd, env=self.env, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'entry does not match', result.stderr)

    def test_stale_mapping(self):
        self.owners('demo-2')
        self.base.write_bytes(self.base.read_bytes() + b'\n')
        result = subprocess.run(self.cmd, env=self.env, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b'base_sha256', result.stderr)
        self.assertFalse(self.out.exists())


if __name__ == '__main__':
    unittest.main()
