import copy
import numpy as np
from solver import Solver
from aco import ACOSolver
from ga import GeneticAlgorithmSolver

class HybridSolver(Solver):
    def __init__(self, workStartTime, workEndTime, orderList, transportConfigList):
        super().__init__(orderList)
        self.aco = ACOSolver(workStartTime, workEndTime, orderList, transportConfigList)
        self.ga = GeneticAlgorithmSolver(workStartTime, workEndTime, orderList, transportConfigList)
        
        self.timeWindowInterface = self.aco.timeWindowInterface
        self.transportConfiguration = transportConfigList
        self.workStartTime = self.aco.workStartTime
        self.workEndTime = self.aco.workEndTime

    def addToOrderList(self, newOrders):
        super().addToOrderList(newOrders)
        self._syncOffsprings()
        self.aco.reset()
        self.ga.reset()

    def deleteFromOrderList(self, indexList):
        c = super().deleteFromOrderList(indexList)
        self._syncOffsprings()
        self.aco.reset()
        self.ga.reset()
        return c

    def _syncOffsprings(self):
        self.aco.orderList = self.orderList
        self.aco.distanceMatrix = self.distanceMatrix
        
        self.ga.orderList = self.orderList
        self.ga.distanceMatrix = self.distanceMatrix

    def _routesToChromosome(self, routes):
        chrom = []
        for r in routes:
            for n in r:
                if n != 0: chrom.append(n)
        return chrom

    def run(self, iterations, n_ants, alpha, beta, rho, Q, currentTimeForHybrid):
        if isinstance(currentTimeForHybrid, str):
            currentTimeForHybrid = self.timeWindowInterface.timeStrToMinutes(currentTimeForHybrid)

        globalBestRoutes = None
        globalBestTime = float('inf')
        globalBestUnvisited = []
        popSize = max(20, n_ants)
        
        for _ in range(iterations):
            GARoutes, GATime, GAUnvisited = self.ga.run(1, popSize)
            ACORoutes, ACOTime, ACOUnvisited = self.aco.run(1, n_ants, alpha, beta, rho, Q, currentTimeForHybrid)
            
            if GATime < globalBestTime:
                globalBestTime = GATime
                globalBestRoutes = GARoutes
                globalBestUnvisited = GAUnvisited
            if ACOTime < globalBestTime:
                globalBestTime = ACOTime
                globalBestRoutes = ACORoutes
                globalBestUnvisited = ACOUnvisited

            if GATime < ACOTime:
                delta = Q / (GATime + 1e-10)
                for r in GARoutes:
                    for i in range(len(r) - 1):
                        u, v = r[i], r[i+1]
                        if u < self.aco.tau.shape[0] and v < self.aco.tau.shape[1]:
                            self.aco.tau[u][v] += delta
            elif ACOTime < GATime:
                chrom = self._routesToChromosome(ACORoutes)
                if len(chrom) == len(self.ga.orderList) - 1:
                    if self.ga.population:
                        self.ga.population.pop()
                        self.ga.population.insert(0, chrom)

        return globalBestRoutes, globalBestTime, globalBestUnvisited