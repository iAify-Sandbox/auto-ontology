"""Focused tests for the container liveness probe."""
import ast
import importlib.util
import os
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

spec = importlib.util.spec_from_file_location(
    'container_healthcheck', Path(__file__).resolve().parents[1] / 'scripts/container-healthcheck.py'
)
healthcheck = importlib.util.module_from_spec(spec)
spec.loader.exec_module(healthcheck)


class ContainerHealthcheckTests(unittest.TestCase):
    def test_modes_and_ports(self):
        cases = [
            ('server', {}, 'http://127.0.0.1:3001/api/health/live'),
            ('server', {'PORT': '4101'}, 'http://127.0.0.1:4101/api/health/live'),
            ('ingestion_service', {}, 'http://127.0.0.1:3002/health/live'),
            ('ingestion_service', {'INGESTION_PORT': '4102'}, 'http://127.0.0.1:4102/health/live'),
        ]
        for mode, environment, url in cases:
            with self.subTest(mode=mode, environment=environment):
                response = MagicMock()
                response.__enter__.return_value.status = 200
                with patch.object(healthcheck.Path, 'read_text', return_value=mode), \
                     patch.dict(healthcheck.os.environ, environment, clear=True), \
                     patch.object(healthcheck.urllib.request, 'urlopen', return_value=response) as probe:
                    healthcheck.main()
                    probe.assert_called_once_with(url, timeout=3)


    def test_server_main_honors_port(self):
        source = (Path(__file__).resolve().parents[1] / 'auto_ontology/server/__main__.py').read_text()
        module = ast.parse(source)
        main = next(node for node in module.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
        namespace = {
            'os': os, 'logger': MagicMock(), 'get_app_version': MagicMock(),
            'create_app': MagicMock(), 'uvicorn': MagicMock(),
        }
        exec(compile(ast.Module(body=[main], type_ignores=[]), '<server main>', 'exec'), namespace)
        for environment, expected in [({}, 3001), ({'PORT': '4101'}, 4101)]:
            with self.subTest(environment=environment), patch.dict(os.environ, environment, clear=True):
                namespace['main']()
                self.assertEqual(namespace['uvicorn'].run.call_args.kwargs['port'], expected)

    def test_network_failure_propagates(self):
        with patch.object(healthcheck.Path, 'read_text', return_value='server'), \
             patch.object(healthcheck.urllib.request, 'urlopen', side_effect=OSError('offline')):
            with self.assertRaises(OSError):
                healthcheck.main()

    def test_unknown_mode_fails(self):
        with patch.object(healthcheck.Path, 'read_text', return_value='unknown'), \
             patch.object(healthcheck.urllib.request, 'urlopen') as probe:
            with self.assertRaises(ValueError):
                healthcheck.main()
            probe.assert_not_called()


if __name__ == '__main__':
    unittest.main()
