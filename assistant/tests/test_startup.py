"""At boot the app can start before the model service is listening."""

import unittest
import urllib.error
from unittest import mock

from assistant.brain import llm


def refused():
    return urllib.error.URLError(ConnectionRefusedError(111, "Connection refused"))


class WarmUp(unittest.TestCase):
    def run_warm_up(self, outcomes, **kwargs):
        calls = []

        def pieces(*args, **kw):
            calls.append(1)
            error = outcomes.pop(0)
            if error:
                raise error
            yield ""

        with mock.patch.object(llm, "_pieces", pieces), mock.patch.object(llm.time, "sleep"):
            llm.warm_up(**kwargs)
        return len(calls)

    def test_waits_for_the_service_to_start(self):
        self.assertEqual(self.run_warm_up([refused(), refused(), None]), 3)

    def test_gives_up_when_it_never_starts(self):
        with self.assertRaises(urllib.error.URLError):
            self.run_warm_up([refused() for _ in range(5)], tries=3)

    def test_a_real_fault_is_not_retried(self):
        with self.assertRaises(urllib.error.HTTPError):
            self.run_warm_up([urllib.error.HTTPError("u", 404, "model not found", {}, None), None])


if __name__ == "__main__":
    unittest.main()
