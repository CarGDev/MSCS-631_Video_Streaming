import unittest

import conftest  # noqa: F401
import rtsp_protocol as r


class RtspProtocolTest(unittest.TestCase):
    def test_setup_request_matches_lab_example(self):
        text = r.build_request(r.SETUP, "movie.Mjpeg", 1, rtp_port=25000)
        self.assertEqual(
            text,
            "SETUP movie.Mjpeg RTSP/1.0\r\nCSeq: 1\r\n"
            "Transport: RTP/UDP; client_port= 25000\r\n",
        )

    def test_play_has_session_and_no_transport(self):
        text = r.build_request(r.PLAY, "movie.Mjpeg", 2, session=123456)
        self.assertIn("Session: 123456", text)
        self.assertNotIn("Transport", text)

    def test_request_errors(self):
        with self.assertRaises(r.RtspError):
            r.build_request(r.SETUP, "m", 1)
        with self.assertRaises(r.RtspError):
            r.build_request(r.PLAY, "m", 1)
        with self.assertRaises(r.RtspError):
            r.build_request("DESCRIBE", "m", 1)
        with self.assertRaises(r.RtspError):
            r.build_request(r.PLAY, "m", 0, session=1)

    def test_parse_request_and_client_port(self):
        text = r.build_request(r.SETUP, "movie.Mjpeg", 1, rtp_port=25000)
        kind, name, cseq, headers = r.parse_request(text)
        self.assertEqual((kind, name, cseq), (r.SETUP, "movie.Mjpeg", 1))
        self.assertEqual(r.parse_client_port(headers), 25000)

    def test_parse_request_rejects_garbage(self):
        for bad in (
            "",
            "HELLO x RTSP/1.0\nCSeq: 1",
            "PLAY x RTSP/1.0\nFoo: 1",
            "PLAY x RTSP/1.0\nCSeq: abc",
        ):
            with self.assertRaises(r.RtspError):
                r.parse_request(bad)

    def test_client_port_validation(self):
        with self.assertRaises(r.RtspError):
            r.parse_client_port(["Transport: RTP/UDP; client_port= 99999"])
        with self.assertRaises(r.RtspError):
            r.parse_client_port(["Transport: RTP/UDP"])

    def test_reply_round_trip(self):
        text = r.build_reply(r.OK_200, 3, 123456)
        self.assertEqual(text, "RTSP/1.0 200 OK\r\nCSeq: 3\r\nSession: 123456\r\n")
        self.assertEqual(r.parse_reply(text), (200, 3, 123456))

    def test_error_replies_have_no_session(self):
        self.assertEqual(
            r.parse_reply(r.build_reply(r.FILE_NOT_FOUND_404, 1)), (404, 1, None)
        )
        self.assertEqual(r.parse_reply(r.build_reply(r.CON_ERR_500, 1))[0], 500)

    def test_parse_session(self):
        self.assertEqual(r.parse_session("Session: 42"), 42)
        with self.assertRaises(r.RtspError):
            r.parse_session("Session: x")


if __name__ == "__main__":
    unittest.main()
