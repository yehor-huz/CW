import matplotlib.pyplot as plt
from prettytable import PrettyTable

class RouteVisualizer:
    def __init__(self, orders, timeWindowInterface, distanceMatrix):
        self._orders = orders
        self._timeWindowInterface = timeWindowInterface
        self._distanceMatrix = distanceMatrix

    def _minutesToString(self, totalMinutes):
        startTimeStr = "08:00:00"
        absolute = totalMinutes
        h = int(absolute // 60) % 24
        m = int(absolute % 60)
        return f"{h:02d}:{m:02d}"

    def _computeArrivalTime(self, route, service_time = 0.0):
        times = [0.0]             
        currentTime = 0.0

        for i in range(len(route) - 1):
            u, v = route[i], route[i + 1]
            travel = float(self._distanceMatrix[u][v])
            arrival = currentTime + travel
            if v == 0:
                times.append(arrival)
                currentTime = arrival 
                continue

            timeWindowStart, timeWindowEnd = self._orders[v].getTimeWindow()
            timeWindowStartMinutes = self._timeWindowInterface.timeStrToMinutes(timeWindowStart)
            wait = max(0.0, timeWindowStartMinutes - arrival)
            startTime = arrival + wait
            serviceTime = startTime + service_time
            times.append(startTime)
            currentTime = serviceTime
        return times

    def printTextSchedule(self, solution):
        for k, route in enumerate(solution):
            if len(route) <= 1:
                continue
            print(f"\n==================Транспорт {k + 1}==================")
            table = PrettyTable()
            table.field_names = ["Маршрут", "Час прибуття", "Вікно", "Очікування", "ID"]
            table.align["Маршрут"] = "l"
            table.align["Час прибуття"] = "c"
            table.align["Вікно"] = "c"
            table.align["Очікування"] = "r"
            table.align["ID"] = "r"

            arrival_times = self._computeArrivalTime(route)

            for i in range(len(route) - 1):
                u, v = route[i], route[i + 1]
                if i + 1 >= len(arrival_times): 
                    break
                
                arr = arrival_times[i + 1]
                arr_str = self._minutesToString(arr)
                if v == 0:
                    table.add_row([f"{u} -> Депо", arr_str, "-", "-", "-"])
                    continue
                timeWindowStart, timeWindowEnd = self._orders[v].getTimeWindow()
                timeWindowStart_m = self._timeWindowInterface.timeStrToMinutes(timeWindowStart)
                wait = max(0.0, timeWindowStart_m - arr)
                wait_str = f"{wait:.0f} хв" if wait > 0 else "-"
                table.add_row([f"{u} -> {v}", arr_str, f"{timeWindowStart} - {timeWindowEnd}", wait_str, self._orders[v].strId])

            print(table)

    def plot_solution(self, solution, newOrders=None, canceledOrders=None):
        if not solution:
            return
        coords = [o.getCoordinates() for o in self._orders]
        X, Y = zip(*coords)
        plt.figure(figsize=(12, 10))
        plt.scatter(X[0], Y[0], c='red', s=200, marker='s', label='Депо', zorder=10)

        for i in range(1, len(coords)):
            color = 'black'
            size = 50
            labelFont = 'black'
            if canceledOrders and i in canceledOrders:
                color = 'purple'
                labelFont = 'purple'
            elif newOrders and i in newOrders:
                color = 'green'
                size = 50
            plt.scatter(X[i], Y[i], c=color, s=size)
            plt.text(X[i] + 0.8, Y[i] + 0.8, str(i), fontsize=9, color=labelFont, fontweight='bold')
        colors = ['blue', 'orange', 'purple', 'cyan', 'brown', 'green']

        for idx, route in enumerate(solution):
            if len(route) <= 1: continue
            c = colors[idx % len(colors)]
            
            try:
                depotReturnIdx = route.index(0, 1)
                activeRoute = route[:depotReturnIdx+1]
                futureRoute = route[depotReturnIdx:]
            except ValueError:
                activeRoute = route
                futureRoute = []
            
            self._drawSingleRoute(activeRoute, coords, c, linestyle='-', label=f"Транспорт {idx+1}")
            
            if len(futureRoute) > 1:
                self._drawSingleRoute(futureRoute, coords, c, linestyle='--', label=None)

        plt.title("Карта маршрутів")
        plt.xlabel("X")
        plt.ylabel("Y")
        plt.grid(True, alpha=0.3)
        plt.legend()
        plt.show()

    def _drawSingleRoute(self, segment, coords, color, linestyle='-', label=None):
        xs = [coords[n][0] for n in segment]
        ys = [coords[n][1] for n in segment]

        plt.plot(xs, ys, color=color, linewidth=2, linestyle=linestyle, label=label, alpha=0.8)

        if len(segment) > 1 and linestyle == '-':
            mid = len(segment) // 2
            x1, y1 = xs[mid - 1], ys[mid - 1]
            x2, y2 = xs[mid], ys[mid]
            plt.arrow(x1, y1, x2 - x1, y2 - y1, head_width=0.5, length_includes_head=True, color=color)