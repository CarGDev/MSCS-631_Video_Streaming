import unittest

import conftest  # noqa: F401
import client_state as s
import rtsp_protocol as r


class ClientStateTest(unittest.TestCase):
    def test_full_cycle(self):
        state = s.INIT
        for request, expected in (
            (r.SETUP, s.READY),
            (r.PLAY, s.PLAYING),
            (r.PAUSE, s.READY),
            (r.PLAY, s.PLAYING),
            (r.TEARDOWN, s.INIT),
        ):
            state = s.next_state(state, request, 200)
            self.assertEqual(state, expected)

    def test_teardown_from_ready(self):
        self.assertEqual(s.next_state(s.READY, r.TEARDOWN, 200), s.INIT)

    def test_error_reply_keeps_state(self):
        self.assertEqual(s.next_state(s.INIT, r.SETUP, 404), s.INIT)

    def test_illegal_transition_keeps_state(self):
        self.assertEqual(s.next_state(s.INIT, r.PLAY, 200), s.INIT)
        self.assertFalse(s.is_allowed(s.INIT, r.PAUSE))
        self.assertTrue(s.is_allowed(s.READY, r.PLAY))


if __name__ == "__main__":
    unittest.main()
