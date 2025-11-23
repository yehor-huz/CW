class Order:
    def __init__(self, x, y, time_window_start, time_window_end):
        self._x = x
        self._y = y
        self._time_window_start = time_window_start
        self._time_window_end = time_window_end
        pass
    def __str__(self):
        out = "".join(f"X: {self._x}\nY: {self._y}\nTW: {self._time_window_start} - {self._time_window_end}\n")
        return out
    def getCoordinates(self):
        return (self._x, self._y)
    def getTimeWindow(self):
        return (self._time_window_start, self._time_window_end)