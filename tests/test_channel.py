import asyncio
import unittest
from unittest import mock

from svitlo_alert import channel


class ChannelFallbackTest(unittest.TestCase):
    def setUp(self):
        channel._last_host = None

    def run_with(self, results):
        calls = []

        async def fake_fetch(session, host, name):
            calls.append(host)
            result = results[host]
            if isinstance(result, Exception):
                raise result
            return result

        with mock.patch.object(channel, "_fetch_latest", fake_fetch):
            try:
                return asyncio.run(channel.latest_post_id(None, "chan")), calls
            except Exception as e:
                return e, calls

    def test_primary_works(self):
        result, calls = self.run_with({"https://t.me": 10, "https://telegram.me": 99})
        self.assertEqual(result, 10)
        self.assertEqual(calls, ["https://t.me"])

    def test_falls_back_to_mirror(self):
        result, calls = self.run_with({"https://t.me": OSError("refused"), "https://telegram.me": 42})
        self.assertEqual(result, 42)
        self.assertEqual(calls, ["https://t.me", "https://telegram.me"])

    def test_all_fail_raises(self):
        result, _ = self.run_with({"https://t.me": OSError("a"), "https://telegram.me": OSError("b")})
        self.assertIsInstance(result, OSError)
        self.assertEqual(str(result), "b")


if __name__ == "__main__":
    unittest.main()
