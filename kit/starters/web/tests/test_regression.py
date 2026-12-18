"""Plays back everything kept in regression/ and compares the answers. To add one: python kit/tools/regression.py keep --help"""
import asyncio
import os
import sys

import pytest
from aiohttp.test_utils import TestClient, TestServer

HERE = os.path.dirname(os.path.abspath(__file__))
PART = os.path.dirname(HERE)
sys.path[:0] = [PART, os.path.join(os.path.dirname(os.path.dirname(PART)), 'kit', 'tools')]
import regression                                               # noqa: E402  (these need the path above)
from core.app import build_app                                  # noqa: E402
from core.recorder import Recorder                              # noqa: E402


async def ask(request, log):
    recorder = Recorder(log)
    try:
        async with TestClient(TestServer(build_app(recorder))) as client:
            url = request['path'] + (f"?{request['query']}" if request['query'] else '')
            r = await client.request(request['method'], url, headers=request['headers'], data=regression.body_bytes(request['body']), allow_redirects=False)
            return {'status': r.status, 'answer': regression.as_data(await r.text())}
    finally:
        recorder.file.close()


@pytest.mark.parametrize('name, case', regression.cases(HERE))
def test_still_works(name, case, tmp_path):
    got = asyncio.run(ask(case['request'], str(tmp_path / 'requests.ndjson')))
    wrong = regression.differences(case['expect'], got, case['ignore'])
    assert not wrong, f"{case['why']}: " + '; '.join(wrong)
