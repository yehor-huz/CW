import random
import numpy as np
from prettytable import PrettyTable
from order import Order
from routeVisualizer import RouteVisualizer
from solver import Solver
from aco import ACOSolver
from ga import GeneticAlgorithmSolver
from hybrid import HybridSolver

class DynamicSimulator:
    def __init__(self, solver, allOrders, transports, solverParams, workStartTime="08:00:00", workEndTime="20:00:00",baseCancelProb=0.05, baseAddProb=0.3, peakFactor=3.0):
        self.solver = solver
        self.transports = transports
        self.solverParams = solverParams
        self.timeWindowInterface = solver.timeWindowInterface
        self.baseCancelProb = baseCancelProb
        self.baseAddProb = baseAddProb
        self.peakFactor = peakFactor
        self.depot = allOrders[0]
        self.pendingOrders = allOrders[1:]
        self.workStartTime = self.timeWindowInterface.timeStrToMinutes(workStartTime)
        self.workEndTime = self.timeWindowInterface.timeStrToMinutes(workEndTime)
        self.currentTime = self.workStartTime
        self._sortOrdersByWindow()

    def _minutesToString(self, totalMinutes):
        h = int(totalMinutes // 60) % 24
        m = int(totalMinutes % 60)
        return f"{h:02d}:{m:02d}"

    def _sortOrdersByWindow(self):
        self.pendingOrders.sort(key=lambda o: self.timeWindowInterface.timeStrToMinutes(o.getTimeWindow()[0]))

    def _getOrdersInWindow(self, windowSizeMinutes=180):
        windowOrders = [self.depot]
        windowEnd = self.currentTime + windowSizeMinutes

        for order in self.pendingOrders:
            startStr, _ = order.getTimeWindow()
            startMin = self.timeWindowInterface.timeStrToMinutes(startStr)
            
            if startMin <= windowEnd:
                windowOrders.append(order)
        
        return windowOrders

    def _calculateStepDuration(self, routes, currentWindowOrders, currentDistanceMatrix):
        maxDuration = 0
        for idx, route in enumerate(routes):
            if len(route) <= 1: continue
            routeDuration = 0
            for i in range(len(route) - 1):
                u = route[i]
                v = route[i+1]                
                dist = currentDistanceMatrix[u][v]
                routeDuration += dist
                
                if v != 0:
                    order = currentWindowOrders[v]
                    startStr, _ = order.getTimeWindow()
                    startMin = self.timeWindowInterface.timeStrToMinutes(startStr)
                    
                    arrivalAbs = self.currentTime + routeDuration
                    if arrivalAbs < startMin:
                        wait = startMin - arrivalAbs
                        routeDuration += wait
            if idx < len(self.transports):
                routeDuration += self.transports[idx].reload_time
            else:
                routeDuration += 0

            if routeDuration > maxDuration:
                maxDuration = routeDuration

        return max(maxDuration, 60)

    def _simulateEvents(self):
        addedLog = []
        cancelledLog = []
        currentHour = self.currentTime / 60.0
        isPeak = 12.0 <= currentHour or currentHour < 16.0
        factor = self.peakFactor if isPeak else 1.0
        cancelProb = min(1.0, self.baseCancelProb * factor)
        addProb = min(1.0, self.baseAddProb * factor)
        if self.pendingOrders and np.random.random() < cancelProb:
            count = 1
            idx = random.randint(0, len(self.pendingOrders) - 1)
            cancelledLog.append(self.pendingOrders.pop(idx))

        minStartTime = int(self.currentTime + 180)
        maxStartTime = int(self.workEndTime - 120)
        
        if minStartTime < maxStartTime and random.random() < addProb:
            count = random.randint(2, 3) if isPeak else random.randint(1, 2)
            for _ in range(count):
                x = random.randint(0, 100)
                y = random.randint(0, 100)

                randomStartMin = random.randint(minStartTime, maxStartTime)
                hStart = int(randomStartMin // 60)
                workEndHour = int(self.workEndTime // 60)
                hEnd = min(hStart + 2, workEndHour)
                
                newOrder = Order(x, y, f"{hStart:02d}:00:00", f"{hEnd:02d}:00:00")
                self.pendingOrders.append(newOrder)
                addedLog.append(newOrder)
            self._sortOrdersByWindow()

        return addedLog, cancelledLog

    def _formatCoord(self, order):
        if hasattr(order, 'x') and hasattr(order, 'y'):
            return f"({order.x}, {order.y})"
        elif hasattr(order, 'getCoordinates'):
            c = order.getCoordinates()
            return f"({c[0]}, {c[1]})"
        return "(?, ?)"

    def _printEventLog(self, added, cancelled):
        if not added and not cancelled:
            return

        print("\n=== ОНОВЛЕННЯ ЧЕРГИ (Dynamic Events) ===")
        table = PrettyTable()
        table.field_names = ["Подія", "Координати", "Вікно", "ID"]
        table.align = "l"

        for o in added:
            tw = f"{o.getTimeWindow()[0]} - {o.getTimeWindow()[1]}"
            table.add_row(["Додано",  self._formatCoord(o), tw, o.strId,])
        
        for o in cancelled:
            tw = f"{o.getTimeWindow()[0]} - {o.getTimeWindow()[1]}"
            table.add_row(["Скасовано", self._formatCoord(o), tw, o.strId])
            
        print(table)

    def run(self):
        step = 1
        while self.currentTime < self.workEndTime:
            if not self.pendingOrders:
                print("\nВсі замовлення доставлені.")
                break
            print(f"\n{'='*65}")
            print(f" ЕТАП {step} | Час: {self._minutesToString(self.currentTime)} | В черзі: {len(self.pendingOrders)}")
            print(f"{'='*65}")
            windowOrders = self._getOrdersInWindow(windowSizeMinutes=180)
            
            if len(windowOrders) <= 1:
                print(">> Немає активних замовлень у поточному вікні. Чекаємо 1 годину")
                self.currentTime += 60
                added, cancelled = self._simulateEvents()
                self._printEventLog(added, cancelled)
                step += 1
                continue
            self.solver.orderList = windowOrders
            self.solver.distanceMatrix = self.solver.formDistanceMatrix(windowOrders)
            if hasattr(self.solver, 'reset'):
                self.solver.reset()
            if isinstance(self.solver, HybridSolver):
                self.solver._syncOffsprings()
            runParams = self.solverParams.copy()
            if isinstance(self.solver, (ACOSolver, HybridSolver)):
                key = 'currentTimeForACO' if isinstance(self.solver, ACOSolver) else 'currentTimeForHybrid'
                runParams[key] = self.currentTime
            routes, cost, unvisited = self.solver.run(**runParams)
            vis = RouteVisualizer(windowOrders, self.timeWindowInterface, self.solver.distanceMatrix)
            vis.printTextSchedule(routes)
            
            print(f">> Час виконання: {cost:.2f}")
            vis.plot_solution(routes)
            duration = self._calculateStepDuration(routes, windowOrders, self.solver.distanceMatrix)
            self.currentTime += duration

            processedIds = set([o.strId for o in windowOrders if o != self.depot])
            self.pendingOrders = [o for o in self.pendingOrders if o.strId not in processedIds]

            added, cancelled = self._simulateEvents()
            self._printEventLog(added, cancelled)
            
            step += 1
        print(f"Фінальний час: {self._minutesToString(self.currentTime)}")
        print(f"Залишок невиконаних: {len(self.pendingOrders)}")