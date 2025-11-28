import copy
import numpy as np
from solver import Solver
from timeWindowInterface import TimeWindowInterface

class ACOSolver(Solver):
    def __init__(self, workStartTime, workEndTime, orderList, transportConfigList):
        super().__init__(orderList)
        self.timeWindowInterface = TimeWindowInterface(workStartTime)
        self.workStartTime = 0
        self.workEndTime = self.timeWindowInterface.timeStrToMinutes(workEndTime)
        self.transportConfiguration = transportConfigList
        self.tau = np.ones((len(orderList), len(orderList)))

    def reset(self):
        n = len(self.orderList)
        if self.tau.shape[0] != n:
            self.tau = np.ones((n, n))

    def addToOrderList(self, newOrders):
        super().addToOrderList(newOrders)
        self.reset()

    def deleteFromOrderList(self, indexList):
        count = super().deleteFromOrderList(indexList)
        self.reset()
        return count

    def _calculateEta(self, currentPoint, nextPoint, currentTime):
        dist = self.distanceMatrix[currentPoint][nextPoint]
        arrivalTime = currentTime + dist

        timeWindow = self.orderList[nextPoint].getTimeWindow()
        openWindowindowTime = self.timeWindowInterface.timeStrToMinutes(timeWindow[0])
        closeWindowTime = self.timeWindowInterface.timeStrToMinutes(timeWindow[1])

        if arrivalTime > closeWindowTime or arrivalTime > self.workEndTime:
            return 0.0
        
        waitTime = max(0, openWindowindowTime - arrivalTime)
        urgencyTime = closeWindowTime - (arrivalTime + waitTime)
        weight = dist + (2.0 * waitTime) + (0.5 * urgencyTime)
        return 1.0 / (weight + 1e-10)
    
    def _buildRoute(self, startOfDayTime, tau, alpha, beta):
        unvisited = set(range(1, len(self.orderList)))
        transport = []
        for config in self.transportConfiguration:
            transport.append({
                'route': [0], 'currentPoint': 0, 'currentTime': startOfDayTime,
                'load': 0, 'capacity': config.capacity, 
                'reloadTime': config.reload_time, 'finished': False
            })

        while unvisited:
            activeIndexes = [i for i, t in enumerate(transport) if not t['finished']]
            if not activeIndexes:
                break
            
            currentTransportId = min(activeIndexes, key=lambda i: transport[i]['currentTime'])
            currentTransport = transport[currentTransportId]
            currentPoint = currentTransport['currentPoint']
            
            possibleRoutes = []
            probabilities = []
      
            if currentTransport['load'] < currentTransport['capacity']:
                for point in unvisited:
                    eta = self._calculateEta(currentPoint, point, currentTransport['currentTime'])
                    if eta > 0:
                        if currentPoint < tau.shape[0] and point < tau.shape[1]:
                            p = (tau[currentPoint][point] ** alpha) * (eta ** beta)
                            possibleRoutes.append(point)
                            probabilities.append(p)

            nextPoint = None
            if not possibleRoutes:
                if currentPoint != 0:
                    nextPoint = 0
                else:
                    currentTransport['finished'] = True
                    continue
            else:
                s = sum(probabilities)
                if s == 0:
                    nextPoint = np.random.choice(possibleRoutes)
                else:
                    probabilities = [p / s for p in probabilities]
                    nextPoint = np.random.choice(possibleRoutes, p=probabilities)
            travelTime = self.distanceMatrix[currentPoint][nextPoint]
            arrivalTime = currentTransport['currentTime'] + travelTime
            if nextPoint == 0:
                if arrivalTime > self.workEndTime:
                    currentTransport['finished'] = True
                    continue
                currentTransport['currentTime'] = arrivalTime + currentTransport['reloadTime']
                currentTransport['load'] = 0
                currentTransport['currentPoint'] = 0
                currentTransport['route'].append(0)
            else:
                timeWindow = self.orderList[nextPoint].getTimeWindow()
                openWindow = self.timeWindowInterface.timeStrToMinutes(timeWindow[0])
                actualOpen = max(arrivalTime, openWindow)
                
                
                if actualOpen > self.workEndTime:
                    currentTransport['finished'] = True
                    continue
                
                currentTransport['currentTime'] = actualOpen
                currentTransport['load'] += 1
                currentTransport['currentPoint'] = nextPoint
                currentTransport['route'].append(nextPoint)
                if nextPoint in unvisited: 
                    unvisited.remove(nextPoint)

        finalRoutes = []
        for t in transport:
            r = t['route']
            if r[-1] != 0: r.append(0)
            finalRoutes.append(r)
        return finalRoutes, list(unvisited)

    def _evaluate(self, solution, unvisitedClients):
        totalTime = 0.0
        for route in solution:
            for i in range(len(route) - 1):
                u, v = route[i], route[i+1]
                totalTime += self.distanceMatrix[u][v]
        return totalTime + (len(unvisitedClients) * 10000)

    def run(self, iterations, n_ants, alpha, beta, rho, Q, currentTimeForACO):
        if isinstance(currentTimeForACO, str):
            currentTimeForACO = self.timeWindowInterface.timeStrToMinutes(currentTimeForACO)
        self.reset()

        bestRoute = None
        bestTime = float('inf')
        bestUnvisited = []
        
        for _ in range(iterations):
            solutions = []
            times = []
            for _ in range(n_ants):
                s, u = self._buildRoute(currentTimeForACO, self.tau, alpha, beta)
                t = self._evaluate(s, u)
                solutions.append(s)
                times.append(t)
                if t < bestTime:
                    bestTime = t
                    bestRoute = copy.deepcopy(s)
                    bestUnvisited = list(u)
            
            self.tau *= (1 - rho)
            for s, t in zip(solutions, times):
                delta = Q / (t + 1e-10)
                for r in s:
                    for i in range(len(r)-1):
                        self.tau[r[i]][r[i+1]] += delta
                        
        return bestRoute, bestTime, bestUnvisited