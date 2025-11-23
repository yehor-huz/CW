import math
import numpy as np
from time_window_interface import TimeWindowInterface
from order import Order

def formDistanceMatrix(orderList: list[Order]):
        n = len(orderList)
        matrix = [[0.0] * n for _ in range(n)]
        
        for i in range(n):
            for j in range(n):
                if i == j:
                    continue
                p1 = orderList[i].getCoordinates()
                p2 = orderList[j].getCoordinates()

                dist = math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)
                
                matrix[i][j] = dist
        return matrix

class ACOInterface():
    def __init__(self, workStartTime, orderList: list[Order]):
        self.timeWindowInterface = TimeWindowInterface(workStartTime)
        self._orderList = orderList
        self._distanceMatrix = formDistanceMatrix(orderList)
        pass

    def addToOrderList(self, newOrders: list[Order]):
        self._orderList.append(newOrders)
        self._distanceMatrix = formDistanceMatrix(self._orderList)

    def deleteFromOrderList(self, indexList: list[int]):
        for index in sorted(indexList, reverse=True):
            if 0 <= index < len(self._orderList):
                del self._orderList[index]
        self._distanceMatrix = formDistanceMatrix(self._orderList)

    def _calculateEta(self, i, j, currentTime):
        time = self._distanceMatrix[i][j]
        arrivalTime = time + currentTime
        coeficient = self.timeWindowInterface.getTimeInfluence(arrivalTime, self._orderList[j])
        
        eta = 1 / (time + time * coeficient)
        return eta
    
    def _calculateTime(self, route, currentTime):
        arrivalTime = currentTime
        timeValue = 0.0
        for i in range(len(route) - 1):
            timeInRoad = self._distanceMatrix[route[i]][route[i+1]]
            arrivalTime += timeInRoad
        return timeValue
    
    def _calculateWeights(self, route, currentTime):
        arrivalTime = currentTime
        timeValue = 0.0
        for i in range(len(route) - 1):
            timeInRoad = self._distanceMatrix[route[i]][route[i+1]]
            arrivalTime += timeInRoad
            coeficient = self.timeWindowInterface.getTimeInfluence(arrivalTime, self._orderList[route[i]])
            isNotInTime = True if not coeficient >= 0 or not coeficient <= -1 else False
            timeValue += timeInRoad + timeInRoad * 1e5 * isNotInTime
        return timeValue
    
    def ACO(self, vehicleCapacity, nAnts, iterations, alpha, beta, rho, Q, currentTimeStr):
        n = len(self._orderList)
        tau = np.ones((n, n))
        bestRoute = None
        bestTime = np.inf
        for _ in range(iterations):
            currentTime = self.timeWindowInterface.parceTime(currentTimeStr)
            for ant in range(nAnts):
                visited = np.zeros(n, dtype=bool)
                route = []
                currentLoad = 0
                depoId = 0
                route.append(depoId)
                while not np.all(visited[1:]):
                    mask = ~visited
                    mask[depoId] = False
                    
                    currentPoint = route[-1]

                    if currentLoad >= vehicleCapacity:
                        route.append(depoId)
                        currentLoad = 0
                        currentTime = self._calculateTime(route, currentTime)
                        continue
                    
                    probabilities = np.zeros(n)
                    for j in range(n):
                        if mask[j]:
                            eta = self._calculateEta(currentPoint, j, currentTime)
                            probabilities[j] = (tau[currentPoint][j] ** alpha)*(eta ** beta)
                    sumProb = np.sum(probabilities)
                    if sumProb == 0:
                        route.append(depoId)
                        currentLoad = 0
                        currentTime = self._calculateTime(route, currentTime)
                        continue

                    probabilities /= sumProb
                    nextPoint = np.random.choice(n, p=probabilities)
                    currentLoad += 1
                    route.append(nextPoint)
                    visited[nextPoint] = True
                if route[-1] != depoId:
                    route.append(depoId)
                routeWeight = self._calculateWeights(route, currentTime)
                if routeWeight < bestTime:
                    bestTime = routeWeight
                    bestRoute = route
                delta = np.zeros((n, n))
                for i in range(len(route) - 1):
                    a, b = route[i], route[i+1]
                    delta[a,b] = Q/routeWeight
                tau = (1-rho) * tau + delta
        return bestRoute, bestTime


    
