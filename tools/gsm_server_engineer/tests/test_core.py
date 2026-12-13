import unittest
from pathlib import Path
import tempfile

from gsm_server_engineer.core import (
    RUNBOOKS,
    redact_sensitive_text,
    resolve_repo_file,
    validate_host_alias,
)


class SafetyPrimitiveTests(unittest.TestCase):
    def test_valid_host_alias(self):
        self.assertEqual(validate_host_alias("pbx-lab_01"), "pbx-lab_01")

    def test_rejects_shell_and_path_injection(self):
        for value in ("pbx; id", "../pbx", "pbx/lab", "pbx.lab", "", "a" * 64):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    validate_host_alias(value)

    def test_redacts_sensitive_fields(self):
        source = (
            "password=secret123 SIM_PIN:1234 api_key=sk-example "
            "IMSI:250991234567890 IMEI=123456789012345 "
            "ICCID=8901234567890123456 phone_number=+79001234567 "
            "serial_number=MODEM-SERIAL-001"
        )
        result = redact_sensitive_text(source)
        for secret in (
            "secret123",
            "1234",
            "sk-example",
            "250991234567890",
            "123456789012345",
            "8901234567890123456",
            "+79001234567",
            "MODEM-SERIAL-001",
        ):
            with self.subTest(secret=secret):
                self.assertNotIn(secret, result)
        self.assertEqual(result.count("[REDACTED]"), 8)

    def test_only_named_runbooks_are_exposed(self):
        self.assertIn("hardware_registry", RUNBOOKS)
        self.assertIn("udev_modemmanager", RUNBOOKS)
        self.assertNotIn("config_yaml", RUNBOOKS)

    def test_repo_path_resolution_blocks_traversal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            inside = resolve_repo_file(root, "docs/runbook.md")
            self.assertEqual(inside, root / "docs" / "runbook.md")
            with self.assertRaises(ValueError):
                resolve_repo_file(root, "../../etc/passwd")


if __name__ == "__main__":
    unittest.main()
