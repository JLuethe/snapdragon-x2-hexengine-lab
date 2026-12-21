import unittest
from shutdown import classify, ORDER


class Shutdown(unittest.TestCase):
    def test_order(self):
        close, *tail = ORDER
        close = 'hex2_main[2]: ' + close + ' num of open handles: 0'
        error = 'listener_android.c:317: Error 0x8000040d: listener response with result 0x0 for ctx'
        ref = 'listener_android.c:190::error: 107: AEE_SUCCESS == (nErr = fastrpc_session_get(domain))'
        for lines, expected in [
            ([close, *tail], 'no_error_seen'),
            ([close, error, *tail], 'listener_badstate_during_close'),
            ([close, ref, *tail], 'session_not_initialized_during_close'),
            ([error, close, *tail], 'investigate'),
            ([close, ref, error, *tail], 'investigate'),
            ([close, ref, *tail[:-1]], 'incomplete'),
            ([close, 'hex2_main[3]:', *tail], 'ambiguous_pid'),
        ]:
            self.assertEqual(classify('\n'.join(lines)), expected)
