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

    def test_observer(self):
        close, *tail = ORDER
        close += ' num of open handles: 0'
        mark = 'listener_android.c:194:listener_acquire domain=3 reason=deinit'
        failure = 'listener_android.c:197::error: 107: AEE_SUCCESS == nErr'

        def journal(*events):
            return '\n'.join('hex2_main[22]: ' + line for line in [close, *events, *tail])

        sample = journal(mark, failure)
        self.assertEqual(classify(sample, 3), 'listener_107_deinit')
        self.assertEqual(classify(sample.replace('deinit\n', 'missing\n'), 3), 'listener_107_missing')
        self.assertEqual(classify(sample), 'investigate')
        self.assertEqual(classify(sample, 2), 'investigate')
        for text in [journal(mark), journal(failure), journal(mark, mark, failure),
                     journal(failure, mark), journal(mark, failure, 'device lost'),
                     sample.replace('107:', '108:'), sample.replace('reason=deinit', 'reason=?'),
                     sample.replace('hex2_main[22]: listener_android', 'other: listener_android')]:
            self.assertEqual(classify(text, 3), 'investigate')
