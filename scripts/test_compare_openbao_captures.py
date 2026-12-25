import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import compare_openbao_captures as review


ROOT = Path(__file__).resolve().parents[1] / "compat"


class CaptureComparisonTests(unittest.TestCase):
    def test_retained_plugin_pairs(self):
        for plugin in ("ldap", "kerberos", "radius"):
            for version in ("2.7.0", "2.7.1", "2.7.2"):
                with self.subTest(plugin=plugin, version=version):
                    root = ROOT / "plugins" / plugin / version
                    before, after = ((root / f"sdk-normal-v{n}/runtime-openapi.json").read_bytes()
                                     for n in (11, 12))
                    self.assertEqual(review.review_copy(before), review.review_copy(after))

    def test_cli_preserves_raw_captures_and_reports_real_changes(self):
        root = ROOT / "onboarding/2.7.1"
        with tempfile.TemporaryDirectory() as tmp:
            paths = [Path(tmp) / f"openapi-v{n}.json" for n in (3, 4)]
            raw = [(root / p.name).read_bytes() for p in paths]
            self.assertNotEqual(*raw)
            for p, data in zip(paths, raw):
                p.write_bytes(data)
            command = [sys.executable, "-EsSB", review.__file__, *paths]
            result = subprocess.run(command, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            for p, data in zip(paths, raw):
                self.assertIn(review.snapshots.sha256(data), result.stdout)
                self.assertEqual(p.read_bytes(), data)
            changed = json.loads(raw[1])
            changed["document"]["paths"]["/sys/namespaces"]["get"]["security"] = []
            paths[1].write_bytes(review.snapshots.canonical_json(changed))
            self.assertEqual(subprocess.run(command, capture_output=True, timeout=10).returncode, 1)

    def test_unreviewed_projections_rejected(self):
        raw = (ROOT / "plugins/ldap/2.7.1/sdk-normal-v12/runtime-openapi.json").read_bytes()
        for field in ("operationId", "summary", "parameters", "reference", "schema"):
            with self.subTest(field=field):
                doc = json.loads(raw)
                get = doc["paths"]["/sys/namespaces"]["get"]
                if field == "parameters":
                    get[field][0]["required"] = False
                elif field == "reference":
                    get["responses"]["200"]["content"]["application/json"]["schema"]["$ref"] = "other"
                elif field == "schema":
                    doc["components"]["schemas"]["NamespacesScanNamespacesResponse"]["changed"] = True
                else:
                    get[field] = "unknown"
                with self.assertRaises(ValueError):
                    review.review_copy(review.snapshots.canonical_json(doc))


if __name__ == "__main__":
    unittest.main()
