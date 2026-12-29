import json
import os
import unittest
from unittest.mock import patch

from caduti_fonti_report.document_analysis import research_host_ollama as host


class ResearchHostOllamaTests(unittest.TestCase):
    def test_refuses_remote_endpoint_before_runtime_call(self):
        with patch.object(host, "_request") as request:
            with self.assertRaisesRegex(host.HostError, "loopback"):
                host.evaluate({}, model="fixture", endpoint="http://example.org:11434")
            request.assert_not_called()

    def test_refuses_dns_endpoint_even_when_named_localhost(self):
        with self.assertRaisesRegex(host.HostError, "loopback"):
            host._endpoint("http://localhost:11434")

    def test_http_request_disables_environment_proxy(self):
        class FakeResponse:
            status = 200
            def read(self, size):
                return b'{"version":"fixture"}'

        class FakeConnection:
            def __init__(self, host_name, port, timeout):
                self.args = (host_name, port, timeout)
            def request(self, method, path, body=None, headers=None):
                self.request_args = (method, path, body, headers)
            def getresponse(self):
                return FakeResponse()
            def close(self):
                pass

        with patch.dict(os.environ, {"HTTP_PROXY": "http://proxy.invalid:8080",
                                     "HTTPS_PROXY": "http://proxy.invalid:8080",
                                     "SSLKEYLOGFILE": "C:\\blocked\\keys.log"}, clear=False), \
                patch.object(host.http.client, "HTTPConnection", side_effect=FakeConnection) as connection:
            self.assertEqual(host._request("http://127.0.0.1:11434", "/api/version", None, 1)["version"],
                             "fixture")
        self.assertEqual(connection.call_args.args, ("127.0.0.1", 11434))
        self.assertEqual(connection.call_args.kwargs["timeout"], 1)

    def test_evaluate_requires_installed_model_and_context_bound_json(self):
        rcp_request = {"context_sha256": "a" * 64, "context": {
            "tracks": [{"track_id": "track-1"}], "authorized_runners": ["local-corpus-research"],
            "previous_increment": {}, "prior_knowledge": None,
        }}
        decision = {"base_context_sha256": "a" * 64, "decision": "continue", "rationale": "local check",
                    "actions": [{"track_id": "track-1", "capability": "local-corpus-research",
                                 "runner": "local-corpus-research", "payload": {"goal": "test"},
                                 "reason": "check", "priority": 1, "expected_gain": 0.2}]}
        responses = [
            {"version": "0.1"},
            {"models": [{"name": "fixture:latest", "digest": "sha256:model"}]},
            {"model_info": {"llama.context_length": 8192}},
            {"message": {"content": json.dumps(decision)}, "prompt_eval_count": 70, "eval_count": 32},
        ]
        with patch.object(host, "_request", side_effect=responses) as request:
            result, metadata = host.evaluate(rcp_request, model="fixture:latest")
        self.assertEqual(result, decision)
        self.assertEqual(metadata["actor"], "host:ollama")
        self.assertEqual(metadata["prompt_eval_count"], 70)
        chat_body = request.call_args_list[-1].args[2]
        self.assertEqual(chat_body["options"]["temperature"], 0)
        self.assertEqual(chat_body["format"]["properties"]["base_context_sha256"]["const"], "a" * 64)

    def test_rejects_cloud_backed_model_before_sending_context(self):
        request = {"context_sha256": "a" * 64, "context": {
            "tracks": [{"track_id": "track-1"}], "authorized_runners": ["local-corpus-research"]}}
        responses = [{"version": "0.1"},
                     {"models": [{"name": "fixture:latest", "digest": "sha256:model",
                                  "remote_host": "https://cloud.example", "remote_model": "fixture"}]},
                     {"model_info": {"llama.context_length": 8192}}]
        with patch.object(host, "_request", side_effect=responses) as request_call:
            with self.assertRaisesRegex(host.HostError, "remote_model_rejected"):
                host.evaluate(request, model="fixture:latest")
        self.assertEqual(request_call.call_count, 3)
        self.assertEqual(request_call.call_args.args[1], "/api/show")

    def test_rejects_context_mismatch_and_unknown_context_size(self):
        request = {"context_sha256": "a" * 64, "context": {
            "tracks": [{"track_id": "track-1"}], "authorized_runners": ["local-corpus-research"]}}
        with self.assertRaisesRegex(host.HostError, "context_unknown"):
            host._model_context({"model_info": {}})
        with patch.object(host, "_request", side_effect=[
                {"version": "0.1"}, {"models": [{"name": "fixture", "digest": "x"}]},
                {"model_info": {"llama.context_length": 8192}},
                {"message": {"content": json.dumps({"base_context_sha256": "b" * 64,
                                                       "decision": "stop", "rationale": "done",
                                                       "actions": []})}}]):
            with self.assertRaisesRegex(host.HostError, "decision_invalid"):
                host.evaluate(request, model="fixture")

    def test_rejects_action_outside_authorized_runner_set(self):
        request = {"context_sha256": "a" * 64, "context": {
            "tracks": [{"track_id": "track-1"}], "authorized_runners": ["local-corpus-research"]}}
        decision = {"base_context_sha256": "a" * 64, "decision": "continue", "rationale": "go",
                    "actions": [{"track_id": "track-1", "capability": "remote-search",
                                 "runner": "remote-search", "payload": {}, "reason": "go",
                                 "priority": 1, "expected_gain": 0.4}]}
        with self.assertRaisesRegex(host.HostError, "outside_rcp_contract"):
            host._validate_decision(decision, request)

    def test_accepts_rcp_search_capability_for_authorized_remote_runner(self):
        request = {"context_sha256": "a" * 64, "context": {
            "tracks": [{"track_id": "track-1"}], "authorized_runners": ["campaign-run"]}}
        decision = {"base_context_sha256": "a" * 64, "decision": "continue", "rationale": "search",
                    "actions": [{"track_id": "track-1", "capability": "search", "runner": "campaign-run",
                                 "payload": {}, "reason": "search", "priority": 1, "expected_gain": 0.3}]}
        self.assertEqual(host._validate_decision(decision, request), decision)

    def test_compaction_preserves_prior_cycle_results_and_provenance(self):
        compact = host._compact_context({"previous_increment": {"checkpoint_version": 3,
            "outcomes": [{"track_id": "track-1", "runner": "local-corpus-research", "status": "NO_RESULT",
                          "result": {"status": "NO_RESULT", "hit_count": 0,
                                     "index_fingerprint": "f" * 64,
                                     "local_corpus_checkpoint_sha256": "c" * 64, "hits": []}}]},
            "prior_knowledge": {"linked_record_count": 1, "linked_records": [
                {"record_id": "record-1", "record_kind": "EvidenceClaim", "review_status": "unreviewed"}]}})
        outcome = compact["previous_increment"]["outcomes"][0]
        self.assertEqual(outcome["status"], "NO_RESULT")
        self.assertEqual(outcome["result"]["index_fingerprint"], "f" * 64)
        self.assertEqual(compact["prior_knowledge"]["linked_records"][0]["record_id"], "record-1")

    def test_compaction_preserves_bibliographic_candidates_and_receipt_hashes(self):
        compact = host._compact_context({"previous_increment": {"outcomes": [{
            "track_id": "track-1", "runner": "campaign-run", "status": "SUCCEEDED",
            "result": {"status": "completed", "receipt_directory": "C:/local/receipt-1",
                       "artifact_sha256": {"report.json": "a" * 64},
                       "native_report": {"source_id": "open_library", "outcomes": [{"query": "Andreoli",
                           "status": "completed", "records": [{"source_id": "open_library",
                              "source_record_id": "OL123", "title": "Dino Andreoli"}]}]}}}]}})
        result = compact["previous_increment"]["outcomes"][0]["result"]
        native = result["native_report"]
        record = native["outcomes"][0]["records"][0]
        self.assertEqual(record["source_record_id"], "OL123")
        self.assertEqual(record["title"], "Dino Andreoli")
        self.assertEqual(result["receipt_reference"], "receipt-1")
        self.assertEqual(result["artifact_sha256"]["report.json"], "a" * 64)


if __name__ == "__main__":
    unittest.main()
