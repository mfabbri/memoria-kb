import json
import hashlib
import os
import subprocess
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from caduti_fonti_report.document_analysis.bibliographic_discovery import (
    campaign_checkpoint, campaign_status, reserve_campaign_cost, dispatch_digest, bounded_runner_cost,
    guarded_dispatch,
)
from caduti_fonti_report.document_analysis.research_import import prepare_source_associations, retrieve_research
from caduti_fonti_report.document_analysis.local_source_registration import register_local_source_document
from caduti_fonti_report.sqlite_store import SQLiteEvidenceStore
from caduti_fonti_report.document_analysis.bibliographic_discovery import campaign_memory, extend_campaign
from caduti_fonti_report.document_analysis.local_corpus import research, update


def local_discovery_fixture(root, store):
    corpus = root / 'corpus'
    (corpus / 'documenti_processati').mkdir(parents=True)
    (corpus / 'risultati').mkdir()
    (corpus / 'documenti_processati' / 'fixture.text.json').write_text(json.dumps({
        '@type': 'ProcessedDocumentText', 'source_document_id': 'fixture',
        'transcription_method': 'external_ocr_unreviewed', 'text': 'fixture',
    }), encoding='utf-8')
    index = root / 'derived.sqlite'
    update(corpus, index)
    research(index, 'fixture', [], store, 'c')
    return str(index)


class CumulativeBudgetTests(unittest.TestCase):
    def test_atomic_shared_budget_and_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp) / 'ledger.sqlite'
            payloads = {key: {'query': key} for key in ('a', 'b')}
            config = {'max_requests': 3, 'approved_attempts': ['a', 'b'],
                      'dispatches': {key: {'runner': 'fixture', 'payload_sha256': dispatch_digest(payloads[key]),
                                           'max_cost': 2} for key in ('a', 'b')}}
            for attempt in ('a', 'b'):
                campaign_checkpoint(db, 'c', config, attempt, max_attempts=2)
            def reserve(attempt):
                return reserve_campaign_cost(db, 'c', attempt, 'fixture', payloads[attempt], 2)['status']
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(reserve, ('a', 'b')))
            self.assertCountEqual(results, ['reserved', 'budget_exhausted'])
            winner = ('a', 'b')[results.index('reserved')]
            self.assertEqual(reserve(winner), 'already_reserved')
            self.assertEqual(campaign_status(db, 'c')['requests_consumed'], 2)
            with self.assertRaises(ValueError):
                reserve_campaign_cost(db, 'c', winner, 'other', payloads[winner], 1)

    def test_sbn_bound_and_missing_runner(self):
        self.assertEqual(bounded_runner_cost('z3950-search', {'max_records': 10}), 13)
        with self.assertRaises(ValueError):
            bounded_runner_cost('unbounded', {})

    def test_association_roundtrip_and_cli(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            db = root / 'store.sqlite'
            SQLiteEvidenceStore(db).init_schema()
            source = root / 'source.txt'
            source.write_text('Fixture archive inventory', encoding='utf-8')
            registry = Path(__file__).resolve().parents[2] / 'memoria-sources/registry/camalanca_fonti.yaml'
            registered = register_local_source_document(database_path=db, file_path=source, source_id='cidra',
                title='Fixture', access_date='2026-12-22', sources_registry=registry, timestamp='', apply=True)
            doc_id = registered['source_document']['document_id']
            provenance = root / 'observation.json'
            provenance.write_text(json.dumps({'source_document_id': doc_id, 'status': 'success'}), encoding='utf-8')
            manifest = root / 'associations.json'
            manifest.write_text(json.dumps({'@type': 'SourceDocumentResearchAssociations', 'associations': [{
                'source_document_id': doc_id, 'scope_id': 'research:fixture', 'relevance': 'Inventory scope',
                'provenance': {'path': provenance.name, 'sha256': hashlib.sha256(provenance.read_bytes()).hexdigest()}
            }]}), encoding='utf-8')
            options = dict(manifest=manifest, database=db, run_id='association-fixture', profiles_index=None)
            self.assertEqual(retrieve_research(database=db, profile_id='research:fixture')['record_count'], 0)
            preview = prepare_source_associations(**options)
            self.assertEqual(preview['inserted_record_count'], 0)
            digest = preview['batch']['payload_hash']
            with self.assertRaises(ValueError):
                prepare_source_associations(**options, apply=True, expected_payload_hash='bad')
            self.assertEqual(prepare_source_associations(**options, apply=True, expected_payload_hash=digest)['inserted_record_count'], 1)
            self.assertEqual(prepare_source_associations(**options, apply=True, expected_payload_hash=digest)['inserted_record_count'], 0)
            launcher = Path(sys.executable).with_name('memoria.exe' if os.name == 'nt' else 'memoria')
            for _ in range(2):
                result = subprocess.run([str(launcher), 'consolidate', 'research-retrieve', '--database', str(db),
                    '--profile-id', 'research:fixture'], check=True, capture_output=True, text=True, encoding='utf-8')
                view = json.loads(result.stdout)
                self.assertEqual(len(view['associated_sources']), 1)
                self.assertEqual(view['candidate_evidence_claims'], [])
            index = root / 'index.jsonld'
            profile_id = 'person:fixture'
            (root / 'profile.jsonld').write_text(json.dumps({'@id': profile_id,
                'identity': {'canonical_name': 'Fixture Person'}, 'seed': {'source': 'fixture', 'payload': {}}}), encoding='utf-8')
            index.write_text(json.dumps({'profiles': [{'@id': profile_id, 'file': 'profile.jsonld'}]}), encoding='utf-8')
            data = json.loads(manifest.read_text(encoding='utf-8'))
            data['associations'][0]['scope_id'] = profile_id
            manifest.write_text(json.dumps(data), encoding='utf-8')
            ledger = root / 'ledger.sqlite'
            config = {'max_requests': 1, 'approved_attempts': ['a'],
                      'memory': {'database': str(db), 'profiles_index': str(index), 'tracks': {'track': [profile_id]}}}
            campaign_checkpoint(ledger, 'c', config, 'a', max_attempts=1)
            before = campaign_memory(ledger, 'c')
            self.assertEqual(before['profiles'][profile_id]['record_count'], 0)
            opts = dict(manifest=manifest, database=db, run_id='profile-association', profiles_index=index)
            preview = prepare_source_associations(**opts)
            prepare_source_associations(**opts, apply=True, expected_payload_hash=preview['batch']['payload_hash'])
            self.assertEqual(len(retrieve_research(database=db, profile_id=profile_id,
                                                   profiles_index=index)['associated_sources']), 1)
            after = campaign_memory(ledger, 'c')
            self.assertNotEqual(before['checkpoint_sha256'], after['checkpoint_sha256'])
            self.assertEqual(len(after['profiles'][profile_id]['memory']['associated_sources']), 1)

    def test_dispatch_requires_checkpoint(self):
        with tempfile.TemporaryDirectory() as temp:
            db = Path(temp) / 'ledger.sqlite'
            payload = {'query': 'test'}
            config = {'max_requests': 2, 'approved_attempts': ['a'],
                      'dispatches': {'a': {'runner': 'fixture', 'payload_sha256': dispatch_digest(payload),
                                           'max_cost': 1, 'track_id': 'track'}}}
            campaign_checkpoint(db, 'c', config, 'a', max_attempts=1)
            with self.assertRaises((ValueError, __import__('sqlite3').OperationalError)):
                guarded_dispatch(db, 'c', 'a', 'fixture', payload, 1, lambda: self.fail('dispatched'))

    def test_profile_memory_and_cross_process_reservation(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            store, ledger = root / 'store.sqlite', root / 'ledger.sqlite'
            SQLiteEvidenceStore(store).init_schema()
            profile_id = 'person:fixture'
            (root / 'profile.jsonld').write_text(json.dumps({'@id': profile_id,
                'identity': {'canonical_name': 'Fixture Person'}, 'seed': {'source': 'fixture', 'payload': {}}}), encoding='utf-8')
            index = root / 'index.jsonld'
            index.write_text(json.dumps({'profiles': [{'@id': profile_id, 'file': 'profile.jsonld'}]}), encoding='utf-8')
            before = (root / 'profile.jsonld').read_bytes(), index.read_bytes()
            payload = {'query': 'fixture'}
            config = {'max_requests': 2, 'approved_attempts': ['a'],
                'memory': {'database': str(store), 'profiles_index': str(index), 'tracks': {'track': [profile_id]}},
                'dispatches': {'a': {'runner': 'fixture', 'payload_sha256': dispatch_digest(payload),
                                    'max_cost': 2, 'track_id': 'track'}}}
            campaign_checkpoint(ledger, 'c', config, 'a', max_attempts=1)
            snapshot = campaign_memory(ledger, 'c')
            self.assertEqual(snapshot['profiles'][profile_id]['record_count'], 0)
            self.assertEqual(campaign_memory(ledger, 'c')['checkpoint_sha256'], snapshot['checkpoint_sha256'])
            code = ("from pathlib import Path; from caduti_fonti_report.document_analysis.bibliographic_discovery "
                    "import reserve_campaign_cost; import sys; "
                    "print(reserve_campaign_cost(Path(sys.argv[1]),'c','a','fixture',{'query':'fixture'},2)['status'])")
            jobs = [subprocess.Popen([sys.executable, '-c', code, str(ledger)], stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, text=True) for _ in range(2)]
            outputs = [job.communicate() for job in jobs]
            self.assertTrue(all(job.returncode == 0 for job in jobs), outputs)
            self.assertCountEqual([out[0].strip() for out in outputs], ['reserved', 'already_reserved'])
            with self.assertRaises(ValueError):
                guarded_dispatch(ledger, 'c', 'a', 'fixture', payload, 2, lambda: self.fail('replayed'))
            with self.assertRaises(ValueError):
                campaign_checkpoint(ledger, 'c', config, 'a', max_attempts=99)
            self.assertEqual(before, ((root / 'profile.jsonld').read_bytes(), index.read_bytes()))

    def test_extend_within_mandate_and_block_replay(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            store, ledger = root / 'store.sqlite', root / 'ledger.sqlite'
            SQLiteEvidenceStore(store).init_schema()
            (root / 'profile.jsonld').write_text(json.dumps({'@id': 'person:fixture',
                'identity': {'canonical_name': 'Fixture Person'}, 'seed': {'source': 'fixture', 'payload': {}}}), encoding='utf-8')
            index = root / 'index.jsonld'
            index.write_text(json.dumps({'profiles': [{'@id': 'person:fixture', 'file': 'profile.jsonld'}]}), encoding='utf-8')
            config = {'max_requests': 3, 'approved_attempts': ['initial'],
                      'allowed_sources': ['open_library'], 'allowed_runners': ['campaign-run'],
                      'memory': {'database': str(store), 'profiles_index': str(index),
                                 'tracks': {'track': ['person:fixture']}}}
            config['memory']['local_corpus_index'] = local_discovery_fixture(root, store)
            campaign_checkpoint(ledger, 'c', config, 'initial', max_attempts=3)
            campaign_memory(ledger, 'c')
            payload = {'source_id': 'open_library', 'queries': ['test'], 'max_requests': 2}
            self.assertEqual(extend_campaign(ledger, 'c', 'a', 'campaign-run', payload, 'track')['status'], 'reserved')
            self.assertEqual(guarded_dispatch(ledger, 'c', 'a', 'campaign-run', payload, 2, lambda: 'done'), 'done')
            extend_campaign(ledger, 'c', 'b', 'campaign-run', {**payload, 'max_requests': 1}, 'track')
            with self.assertRaisesRegex(ValueError, 'already_reserved'):
                guarded_dispatch(ledger, 'c', 'b', 'campaign-run', {**payload, 'max_requests': 1}, 1, lambda: None)
            with self.assertRaises(ValueError):
                extend_campaign(ledger, 'c', 'bad', 'campaign-run', {**payload, 'source_id': 'other'}, 'track')

    def test_cli_shared_budget_stops_before_transport(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            store, ledger = root / 'store.sqlite', root / 'ledger.sqlite'
            SQLiteEvidenceStore(store).init_schema()
            (root / 'profile.jsonld').write_text(json.dumps({'@id': 'person:fixture',
                'identity': {'canonical_name': 'Fixture Person'}, 'seed': {'source': 'fixture', 'payload': {}}}), encoding='utf-8')
            index = root / 'index.jsonld'
            index.write_text(json.dumps({'profiles': [{'@id': 'person:fixture', 'file': 'profile.jsonld'}]}), encoding='utf-8')
            config = {'max_requests': 3, 'approved_attempts': ['initial'],
                      'allowed_sources': ['opac_sbn', 'bnf_catalogue'],
                      'allowed_runners': ['z3950-search', 'bnf-search'],
                      'memory': {'database': str(store), 'profiles_index': str(index),
                                 'tracks': {'track': ['person:fixture']}}}
            config['memory']['local_corpus_index'] = local_discovery_fixture(root, store)
            campaign_checkpoint(ledger, 'c', config, 'initial', max_attempts=3)
            campaign_memory(ledger, 'c')
            sbn = {'source_id': 'opac_sbn', 'query': 'fixture', 'max_records': 1}
            bnf = {'source_id': 'bnf_catalogue', 'query': 'fixture'}
            extend_campaign(ledger, 'c', 'sbn', 'z3950-search', sbn, 'track')
            extend_campaign(ledger, 'c', 'bnf', 'bnf-search', bnf, 'track')
            # Simulate interruption immediately after the first runner's reservation.
            guarded_dispatch(ledger, 'c', 'bnf', 'bnf-search', bnf, 1, lambda: None)
            launcher = Path(sys.executable).with_name('memoria.exe' if os.name == 'nt' else 'memoria')
            source = root / 'sbn.json'
            source.write_text(json.dumps(sbn), encoding='utf-8')
            result = subprocess.run([str(launcher), 'bibliography', 'z3950-search', '--input', str(source),
                '--run-dir', str(root / 'run'), '--campaign-ledger', str(ledger), '--campaign-id', 'c',
                '--campaign-attempt', 'sbn'], capture_output=True, text=True, encoding='utf-8')
            self.assertEqual(result.returncode, 2)
            self.assertIn('budget_exhausted', result.stderr)
            self.assertFalse((root / 'run').exists())
            self.assertEqual(campaign_status(ledger, 'c')['requests_consumed'], 1)


if __name__ == '__main__':
    unittest.main()
