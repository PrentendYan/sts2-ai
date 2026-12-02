# -*- coding: utf-8 -*-
"""Clean stop for trainers: SIGUSR1 / SIGTERM only set a flag; the main loop checks it at the end of an
iteration, writes ckpt_latest.pt and exits normally (workers are stopped as at a normal exit)."""

import signal


class StopFlag:
    def __init__(self):
        self.requested, self.sig = False, None

    def _handler(self, signum, frame):
        self.requested, self.sig = True, signal.Signals(signum).name


def install(sigs=(signal.SIGUSR1, signal.SIGTERM)):
    flag = StopFlag()
    for s in sigs:
        signal.signal(s, flag._handler)
    return flag
