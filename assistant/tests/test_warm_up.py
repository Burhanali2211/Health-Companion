"""The model must load even if the service fails once just after boot."""

import io
import unittest
import urllib.error
from unittest import mock

from assistant.brain import llm


def failure(code):
    return urllib.error.HTTPError("http://127.0.0.1", code, "no", {}, io.BytesIO())


class WarmUp(unittest.TestCase):
    def run_with(self, *results):
        with mock.patch.object(llm, "_pieces", side_effect=list(results)) as pieces, mock.patch.object(llm.time, "sleep"):
            llm.warm_up()
        return pieces.call_count

    def test_a_server_error_is_tried_again(self):
        self.assertEqual(self.run_with(failure(500), iter([])), 2)

    def test_it_gives_up_after_a_few_server_errors(self):
        with self.assertRaises(urllib.error.HTTPError):
            self.run_with(*[failure(500)] * 10)

    def test_a_missing_model_is_not_tried_again(self):
        with self.assertRaises(urllib.error.HTTPError):
            self.run_with(failure(404))
