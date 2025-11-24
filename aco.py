import copy
import math
import numpy as np
from time_window_interface import TimeWindowInterface
from order import Order
from transportConfig import transportConfig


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
    def __init__(self, workStartTime, workEndTime, orderList: list[Order], transportConfigList: list[transportConfig]):
        self.timeWindowInterface = TimeWindowInterface(workStartTime)
        self.workStartTime = 0
        self.workEndTime = self.timeWindowInterface.timeStrToMinutes(workEndTime)
        self._orderList = orderList
        self._transportCnfig = transportConfigList
        self._distanceMatrix = formDistanceMatrix(orderList)

    def _calculateEta(self, currentPoint, nextPoint, currentTime):
        dist = self._distanceMatrix[currentPoint][nextPoint]
        arrivalTime = currentTime + dist

        tw = self._orderList[nextPoint].getTimeWindow()
        openWindowTime = self.timeWindowInterface.timeStrToMinutes(tw[0])
        closeWindowTime = self.timeWindowInterface.timeStrToMinutes(tw[1])

        if arrivalTime > closeWindowTime or arrivalTime > self.workEndTime:
            return 0.0
        
        waitTime = max(0, openWindowTime - arrivalTime)
        urgencyTime = closeWindowTime - (arrivalTime + waitTime)

        weight = dist + (2.0 * waitTime) + (0.5 * urgencyTime)

        return 1.0 / (weight + 1e-10)
    
    def _buildRoute(self, startOfDayTime, tau, alpha, beta):
            unvisited = set(range(1, len(self._orderList)))
            
            vehicles = []
            for t_conf in self._transportCnfig:
                vehicles.append({
                    'route': [0],          
                    'currPoint': 0,        
                    'currTime': startOfDayTime,
                    'load': 0,             
                    'capacity': t_conf.capacity,
                    'reloadTime': t_conf.reload_time,
                    'finished': False      
                })

            while unvisited:
                active_indices = [i for i, v in enumerate(vehicles) if not v['finished']]
                
                if not active_indices:
                    break 

                v_idx = min(active_indices, key=lambda i: vehicles[i]['currTime'])
                vehicle = vehicles[v_idx]

                currentPoint = vehicle['currPoint']
                currentTime = vehicle['currTime']
                
                possibleRoutes = []
                probabilities = []
                
                isFull = (vehicle['load'] >= vehicle['capacity'])                
                if not isFull:
                    for point in unvisited:
                        eta = self._calculateEta(currentPoint, point, currentTime)
                        if eta > 0:
                            tauLocal = tau[currentPoint][point]
                            p = (tauLocal ** alpha) * (eta ** beta)
                            possibleRoutes.append(point)
                            probabilities.append(p)

                nextPoint = None

                if not possibleRoutes:
                    if currentPoint != 0:
                        nextPoint = 0
                    else:
                        vehicle['finished'] = True
                        continue
                else:

                    s = sum(probabilities)
                    probabilities = [p / s for p in probabilities]
                    nextPoint = np.random.choice(possibleRoutes, p=probabilities)


                travelTime = self._distanceMatrix[currentPoint][nextPoint]
                arrivalTime = currentTime + travelTime

                if nextPoint == 0:
                    if arrivalTime > self.workEndTime:
                        vehicle['finished'] = True
                        continue
                    
                    vehicle['currTime'] = arrivalTime + vehicle['reloadTime']
                    vehicle['load'] = 0
                    vehicle['currPoint'] = 0
                    vehicle['route'].append(0)
                else:

                    tw = self._orderList[nextPoint].getTimeWindow()
                    openWindowTime = self.timeWindowInterface.timeStrToMinutes(tw[0])
                    
                    actualOpen = max(arrivalTime, openWindowTime)
                    finishService = actualOpen
                    
                    if finishService > self.workEndTime:

                        vehicle['finished'] = True
                        continue
                    
                    vehicle['currTime'] = finishService
                    vehicle['load'] += 1
                    vehicle['currPoint'] = nextPoint
                    vehicle['route'].append(nextPoint)
                    
                    if nextPoint in unvisited:
                        unvisited.remove(nextPoint)

            transportSolution = []
            for v in vehicles:
                route = v['route']
                if route[-1] != 0:
                    route.append(0)
                transportSolution.append(route)

            return transportSolution, list(unvisited)

    def _evaluate(self, solution, unvisitedClients):
        totalTime = 0.0
        for route in solution:
            for i in range(len(route) - 1):
                u, v = route[i], route[i+1]
                totalTime += self._distanceMatrix[u][v]

        penaltyForUnvisited = len(unvisitedClients) * 1e6
        return totalTime + penaltyForUnvisited

    def ACO(self, iterations, n_ants, alpha, beta, rho, Q, currentTimeForACO):
        bestRoute = None
        bestTime = float('inf')
        bestUnvisited = []
        
        dimension = len(self._orderList)
        tau = np.ones((dimension, dimension))
        
        for i in range(iterations):
            solutionsPerIteration = []
            timePerIteration = []
            
            for _ in range(n_ants):
                solution, unvisited = self._buildRoute(currentTimeForACO, tau, alpha, beta)
                time = self._evaluate(solution, unvisited)
                
                solutionsPerIteration.append(solution)
                timePerIteration.append(time)
                
                if time < bestTime:
                    bestTime = time
                    bestRoute = copy.deepcopy(solution)
                    bestUnvisited = list(unvisited)
            tau *= (1 - rho)
            for solution, time in zip(solutionsPerIteration, timePerIteration):
                delta = Q / (time + 1e-10)
                for route in solution:
                    for idx in range(len(route) - 1):
                        u, v = route[idx], route[idx+1]
                        tau[u][v] += delta
                        # tau[v][u] += delta
                        
        return bestRoute, bestTime, bestUnvisited
    
    def addToOrderList(self, newOrders: list[Order]):
        self._orderList.extend(newOrders)
        self._distanceMatrix = formDistanceMatrix(self._orderList)

    def deleteFromOrderList(self, indexList: list[int]):
        count = 0
        for index in sorted(indexList, reverse=True):
            if 0 < index < len(self._orderList):
                del self._orderList[index]
                count += 1
        self._distanceMatrix = formDistanceMatrix(self._orderList)
        return count