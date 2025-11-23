from order import Order
from time_window_interface import TimeWindowInterface

start = "08:00:00"
order = Order(1, 1, "10:30:00", "11:30:00")
interface = TimeWindowInterface(start)
currentTime = "09:30:00"
currentTimeFloat = interface.parceTime(currentTime)
print(interface.getTimeInfluence(currentTimeFloat, order))
currentTime = "10:30:00"
currentTimeFloat = interface.parceTime(currentTime)
print(interface.getTimeInfluence(currentTimeFloat, order))

