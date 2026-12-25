import json
import io
from contextlib import redirect_stdout, redirect_stderr
import unittest
from collections import Counter
from unittest.mock import patch

import openbao_2_7_4_capture as runner
import openbao_maintenance_profiles as profiles


class PatchCaptureTests(unittest.TestCase):
    def setUp(self):
        self.maintenance = runner.maintenance
        self.pins = self.maintenance.PINS.copy()
        self.inputs = self.maintenance.tls.INPUTS

    def tearDown(self):
        self.assertEqual(self.maintenance.PINS, self.pins)
        self.assertIs(self.maintenance.tls.INPUTS, self.inputs)

    def test_scoped_capture(self):
        def capture(version):
            self.assertEqual(version, "2.7.4")
            self.assertEqual(self.maintenance.PINS, {**self.pins, version: runner.IMAGE})
            self.assertIn("scripts/openbao_2_7_4_capture.py", self.maintenance.input_hashes())

        with patch.object(self.maintenance, "capture", side_effect=capture) as call:
            runner.run()
            call.assert_called_once_with("2.7.4")

    def test_ci_stdout_is_reserved_for_json(self):
        import openbao_current_ci as ci
        with patch.object(self.maintenance, "verify_signature") as verify, \
                redirect_stdout(io.StringIO()) as output, redirect_stderr(io.StringIO()):
            ci.RELEASES["2.7.4"].verify_signature()
            verify.assert_called_once_with("2.7.4")
            self.assertEqual(output.getvalue(), "")

    def test_candidate_and_normal_registry_match(self):
        candidate = profiles.candidate()
        self.assertFalse(candidate["routable"])
        self.assertIn("2.7.4", candidate["versions"])
        self.assertNotIn("2.7.4", candidate["routable_versions"])
        normal = profiles.normal_registry()
        self.assertIn("2.7.4", normal["routable_versions"])
        self.assertEqual(profiles.registry.maintenance_rust(normal),
                         profiles.registry.rust_output(candidate, verification_candidate=True))

    def test_initial_candidate_is_not_normal_evidence(self):
        path = profiles.patch.ROOT / "compat/onboarding/2.7.4/sdk-candidate-tls.json"
        raw = profiles.base.read_regular_file(path, 256 * 1024)
        self.assertEqual(profiles.base.sha256(raw),
                         "10098d916fbcd3feeb5a7319459d9d5d307be1e46f1c226c1f61b96d981bfee6")
        report = profiles.base.parse_json(raw, 256 * 1024)
        self.assertEqual(report["scope"], "strict-candidate-only")
        self.assertIs(report["routable"], False)
        self.assertEqual(report["outcome"], "passed")
        self.assertEqual(report["version"], runner.VERSION)
        self.assertEqual(report["candidate_generated_rust_sha256"], profiles.registry.EXPECTED_RUST_SHA256)

    def test_reviewed_schema_delta(self):
        root = profiles.patch.ROOT / "compat/onboarding"

        def read(version, name):
            return json.loads(profiles.base.read_regular_file(root / version / name, 1024 * 1024))

        old = read("2.7.3", "openapi.json")
        new = read("2.7.4", "openapi.json")
        report = read("2.7.4", "report.json")
        self.assertFalse(report["routable"])
        self.assertEqual(report["openapi_sha256"],
                         profiles.ARTIFACTS["2.7.4"][0])
        for obj in (report, new):
            self.assertEqual(obj["version"], runner.VERSION)
            self.assertEqual((obj["image_index_digest"], obj["image_linux_amd64_digest"]), runner.IMAGE)
        for key in ("image_index_digest", "image_linux_amd64_digest", "version"):
            new[key] = old[key]
        self.assertEqual(new["document"]["info"]["version"], runner.VERSION)
        new["document"]["info"]["version"] = "2.7.3"
        changes = Counter()
        previous = old["document"]["components"]["schemas"]
        for name, schema in new["document"]["components"]["schemas"].items():
            for field, prop in schema.get("properties", {}).items():
                before = previous[name]["properties"][field]
                for key, value in (("format", "lowercase"), ("deprecated", True)):
                    if key not in before and prop.get(key) == value:
                        changes[name[:3], field, key] += 1
                        del prop[key]
        self.assertEqual(changes, {
            ("Pki", "format", "format"): 16,
            ("Pki", "revocation_signature_algorithm", "format"): 2,
            ("Pki", "tidy_revocation_list", "deprecated"): 2,
            ("Ssh", "key_type", "format"): 2,
            ("Tra", "type", "format"): 3,
            ("Tra", "salt_length", "format"): 4,
            ("Tra", "derived_key_type", "format"): 1,
        })
        self.assertEqual(old, new)

    def test_image_verification_failure_never_starts_server(self):
        with patch.object(self.maintenance, "verify_signature", side_effect=ValueError) as verify, \
                patch.object(self.maintenance, "capture") as capture:
            with self.assertRaises(ValueError):
                runner.run(image_only=True)
            verify.assert_called_once_with("2.7.4")
            capture.assert_not_called()


if __name__ == "__main__":
    unittest.main()
