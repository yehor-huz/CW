import random
from solver import Solver
from timeWindowInterface import TimeWindowInterface

class GeneticAlgorithmSolver(Solver):
    def __init__(self, workStartTime, workEndTime, orderList, transportConfigList):
        super().__init__(orderList)
        self.timeWindowInterface = TimeWindowInterface(workStartTime)
        self.workStartTime = 0
        self.workEndTime = self.timeWindowInterface.timeStrToMinutes(workEndTime)
        self.transportConfiguration = transportConfigList
        self.population = []

    def reset(self):
        self.population = []

    def addToOrderList(self, newOrders):
        super().addToOrderList(newOrders)
        self.reset()

    def deleteFromOrderList(self, indexList):
        c = super().deleteFromOrderList(indexList)
        self.reset()
        return c

    def _calculateArrivalTime(self, currentTime, currentPoint, nextPoint):
        travelTime = self.distanceMatrix[currentPoint][nextPoint]
        arrivalTime = currentTime + travelTime
        timeWindow = self.orderList[nextPoint].getTimeWindow()
        openWindow = self.timeWindowInterface.timeStrToMinutes(timeWindow[0])
        closeWindow = self.timeWindowInterface.timeStrToMinutes(timeWindow[1])

        if arrivalTime > closeWindow or arrivalTime > self.workEndTime:
            return None
        
        actual = max(arrivalTime, openWindow)
        if actual > self.workEndTime: return None
        return actual

    def _decode(self, chromosome):
        unvisited = []
        transport = []
        for configuration in self.transportConfiguration:
            transport.append({
                'route': [0], 'currentPoint': 0, 'currentTime': 0, 
                'load': 0, 'capacity': configuration.capacity,
                'reloadTime': configuration.reload_time, 'finished': False
            })

        for orderId in chromosome:
            validTransport = []
            for idx, t in enumerate(transport):
                if t['finished']: continue
                
                actualArrivalTime = t['currentTime']
                currentPoint = t['currentPoint']
                reload = False

                if t['load'] >= t['capacity']:
                    dist = self.distanceMatrix[t['currentPoint']][0]
                    arrivalTime = t['currentTime'] + dist
                    if arrivalTime > self.workEndTime:
                        continue
                    actualArrivalTime = arrivalTime + t['reloadTime']
                    currentPoint = 0
                    reload = True
                
                time = self._calculateArrivalTime(actualArrivalTime, currentPoint, orderId)
                if time is not None:
                    validTransport.append((idx, time, reload))

            if not validTransport:
                unvisited.append(orderId)
            else:
                currentTransportId, time, reloadNeeded = min(validTransport, key=lambda x: x[1])
                t = transport[currentTransportId]
                if reloadNeeded:
                    t['route'].append(0)
                    t['currentPoint'] = 0
                    t['load'] = 0
                t['currentTime'] = time
                t['load'] += 1
                t['currentPoint'] = orderId
                t['route'].append(orderId)

        routes = []
        for t in transport:
            r = t['route']
            if r[-1] != 0: r.append(0)
            routes.append(r)
        return routes, unvisited

    def _evaluate(self, routes, unvisited):
        time = 0
        for r in routes:
            for i in range(len(r)-1):
                time += self.distanceMatrix[r[i]][r[i+1]]
        return time + (len(unvisited) * 10000)

    def _crossover(self, p1, p2):
        size = len(p1)
        if size < 2: return p1[:]
        a, b = sorted(random.sample(range(size), 2))
        child = [-1] * size
        child[a:b] = p1[a:b]
        pos = b
        for g in p2:
            if g not in child:
                if pos >= size: pos = 0
                child[pos] = g
                pos += 1
        return child

    def _mutate(self, chrom):
        if len(chrom) < 2: return
        a, b = random.sample(range(len(chrom)), 2)
        chrom[a], chrom[b] = chrom[b], chrom[a]

    def run(self, iterations, populationSize, mutationRate=0.1):
        genePool = list(range(1, len(self.orderList)))
        
        if not self.population or len(self.population[0]) != len(genePool):
            self.population = []
            sortedId = sorted(genePool, key=lambda x: self.timeWindowInterface.timeStrToMinutes(self.orderList[x].getTimeWindow()[0]))
            self.population.append(sortedId)
            for _ in range(populationSize - 1):
                ind = genePool[:]
                random.shuffle(ind)
                self.population.append(ind)

        bestRoute = None
        bestTime = float('inf')
        bestUnvisited = []

        for _ in range(iterations):
            scoroutes = []
            for ind in self.population:
                route, unvisited = self._decode(ind)
                time = self._evaluate(route, unvisited)
                scoroutes.append((time, ind))
                if time < bestTime:
                    bestTime = time
                    bestRoute = route
                    bestUnvisited = unvisited
            
            scoroutes.sort(key=lambda x: x[0])
            self.population = [s[1] for s in scoroutes[:int(populationSize * 0.5)]]
            
            while len(self.population) < populationSize:
                p1 = random.choice(self.population)
                p2 = random.choice(self.population)
                ch = self._crossover(p1, p2)
                if random.random() < mutationRate: self._mutate(ch)
                self.population.append(ch)

        return bestRoute, bestTime, bestUnvisited