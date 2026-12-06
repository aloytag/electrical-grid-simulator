"""The lazy desktop notifier must be a process-wide singleton.

_get_notifier() in lib/electricalGraph.py builds the DesktopNotifierSync on
first use (possibly from a non-main thread, since the update check runs in
a thread pool). Every call must return the same instance.

Run with the development venv:

    /home/usuario/.venv-main/bin/python tests/test_lazy_notifier.py
"""

import os
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, '..', 'src', 'electricalsim')
sys.path.insert(0, SRC)


def test_get_notifier_returns_singleton():
    import lib.electricalGraph as eg

    results = []
    barrier = threading.Barrier(4)

    def worker():
        barrier.wait()  # maximize contention on the first call
        results.append(eg._get_notifier())

    threads = [threading.Thread(target=worker) for _ in range(4)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()

    assert len(results) == 4
    first = results[0]
    assert all(r is first for r in results), (
        '_get_notifier() created more than one notifier instance')


if __name__ == '__main__':
    test_get_notifier_returns_singleton()
    print('OK')
