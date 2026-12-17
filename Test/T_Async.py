"""Resume integration tests on the UI thread while background jobs run."""
import time

def Run_Steps(Root, Steps):
    def _Resume():
        try:
            Delay = next(Steps)
        except StopIteration:
            return
        Root.After(Delay,_Resume)
    _Resume()

def Wait_Export(View):
    Task = View._Export_Task
    Start = time.monotonic()
    while Task._Ended is None:
        assert time.monotonic()-Start<20,Task._Progress
        yield 50
    assert Task._State=="Completed",Task._Progress
