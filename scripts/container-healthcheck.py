# SPDX-License-Identifier: Apache-2.0
"""Probe the liveness endpoint for the entrypoint's selected service."""
import os
import urllib.request
from pathlib import Path


def main():
    mode = Path('/tmp/auto-ontology-mode').read_text().strip()
    if mode == 'server':
        port, path = os.environ.get('PORT', '3001'), '/api/health/live'
    elif mode == 'ingestion_service':
        port, path = os.environ.get('INGESTION_PORT', '3002'), '/health/live'
    else:
        raise ValueError(f'Unsupported healthcheck mode: {mode}')
    with urllib.request.urlopen(f'http://127.0.0.1:{port}{path}', timeout=3) as response:
        if response.status != 200:
            raise RuntimeError(f'Unexpected health status: {response.status}')


if __name__ == '__main__':
    main()
