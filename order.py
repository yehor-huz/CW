import uuid
class Order:
    def __init__(self, x, y, timeWindowStart, timeWindowEnd):
        self.id = uuid.uuid1()
        self.strId= str(self.id)
        self._x = x
        self._y = y
        self._timeWindowStart = timeWindowStart
        self._timeWindowEnd = timeWindowEnd
        pass
    def __str__(self):
        return "".join(f"ID: {self.strId}\nX: {self._x}\nY: {self._y}\nTW: {self._timeWindowStart} - {self._timeWindowEnd}\n")
    def getCoordinates(self):
        return (self._x, self._y)
    def getTimeWindow(self):
        return (self._timeWindowStart, self._timeWindowEnd)