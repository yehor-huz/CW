import math
import random
import copy
import numpy as np
from time_window_interface import TimeWindowInterface
from order import Order
from transportConfig import transportConfig

def formDistanceMatrix(orderList: list[Order]):
    n = len(orderList)
    matrix = [[0.0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            if i == j: continue
            p1 = orderList[i].getCoordinates()
            p2 = orderList[j].getCoordinates()
            dist = math.sqrt((p1[0] - p2[0])**2 + (p1[1] - p2[1])**2)
            matrix[i][j] = dist
    return matrix

class GeneticAlgorithmSolver: 
    def __init__(self, workStartTime, workEndTime, orderList: list[Order], transportConfigList: list[transportConfig]):
         self.timeWindowInterface = TimeWindowInterface(workStartTime)
         self.workStartTime = 0
         self.workEndTime = self.timeWindowInterface.timeStrToMinutes(workEndTime)
         self._orderList = orderList
         self._transportCnfig = transportConfigList
         self._distanceMatrix = formDistanceMatrix(orderList)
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

    def _calculate_arrival_metrics(self, current_time, current_point, next_point):
        travel_time = self._distanceMatrix[current_point][next_point]
        arrival_time = current_time + travel_time
        
        tw = self._orderList[next_point].getTimeWindow()
        open_window = self.timeWindowInterface.timeStrToMinutes(tw[0])
        close_window = self.timeWindowInterface.timeStrToMinutes(tw[1])
        
        if arrival_time > close_window or arrival_time > self.workEndTime:
            return None
            
        actual_start = max(arrival_time, open_window)
        finish_service = actual_start 
        
        if finish_service > self.workEndTime:
            return None
            
        return finish_service

    def _decode(self, chromosome):
        unvisited = []
        vehicles = []
        for t_conf in self._transportCnfig:
            vehicles.append({
                'route': [0],
                'currPoint': 0,
                'currTime': 0, 
                'load': 0,
                'capacity': t_conf.capacity,
                'reloadTime': t_conf.reload_time,
                'finished': False
            })

        queue = list(chromosome)
        
        for customer_id in queue:
            valid_vehicles = []
            
            for v_idx, v in enumerate(vehicles):
                if v['finished']:
                    continue
                
                if v['load'] >= v['capacity']:
                    dist_depot = self._distanceMatrix[v['currPoint']][0]
                    arr_depot = v['currTime'] + dist_depot
                    if arr_depot > self.workEndTime:
                        continue
                    
                    new_time = arr_depot + v['reloadTime']
                    metrics = self._calculate_arrival_metrics(new_time, 0, customer_id)
                else:
                    metrics = self._calculate_arrival_metrics(v['currTime'], v['currPoint'], customer_id)
                
                if metrics is not None:
                    valid_vehicles.append((v_idx, metrics))

            if not valid_vehicles:
                unvisited.append(customer_id)
            else:
                best_v_idx, finish_time = min(valid_vehicles, key=lambda x: x[1])
                v = vehicles[best_v_idx]
                
                if v['load'] >= v['capacity']:
                    dist_depot = self._distanceMatrix[v['currPoint']][0]
                    v['currTime'] += dist_depot + v['reloadTime']
                    v['currPoint'] = 0
                    v['load'] = 0
                    v['route'].append(0)
                
                v['currTime'] = finish_time
                v['load'] += 1
                v['currPoint'] = customer_id
                v['route'].append(customer_id)

        final_routes = []
        for v in vehicles:
            route = v['route']
            if route[-1] != 0:
                route.append(0)
            final_routes.append(route)
            
        return final_routes, unvisited

    def _evaluate(self, routes, unvisited):
        total_dist = 0
        for route in routes:
            for i in range(len(route) - 1):
                u, v = route[i], route[i+1]
                total_dist += self._distanceMatrix[u][v]
        
        penalty = len(unvisited) * 10000
        return total_dist + penalty

    def _crossover(self, p1, p2):
        size = len(p1)
        a, b = sorted(random.sample(range(size), 2))
        child = [-1] * size
        child[a:b] = p1[a:b]
        
        pos = b
        for gene in p2:
            if gene not in child:
                if pos >= size:
                    pos = 0
                child[pos] = gene
                pos += 1
        return child

    def _mutate(self, chromosome):
        a, b = random.sample(range(len(chromosome)), 2)
        chromosome[a], chromosome[b] = chromosome[b], chromosome[a]

    def GA(self, iterations, population_size, mutation_rate=0.1):
        gene_pool = list(range(1, len(self._orderList)))
        
        population = []
        
        sorted_ind = sorted(gene_pool, key=lambda x: self.timeWindowInterface.timeStrToMinutes(self._orderList[x].getTimeWindow()[0]))
        population.append(sorted_ind)
        
        for _ in range(population_size - 1):
            ind = gene_pool[:]
            random.shuffle(ind)
            population.append(ind)

        best_global_routes = None
        best_global_cost = float('inf')
        best_global_unvisited = []

        for _ in range(iterations):
            scores = []
            for ind in population:
                routes, unvisited = self._decode(ind)
                cost = self._evaluate(routes, unvisited)
                scores.append((cost, ind))
                
                if cost < best_global_cost:
                    best_global_cost = cost
                    best_global_routes = routes
                    best_global_unvisited = unvisited

            scores.sort(key=lambda x: x[0])
            population = [x[1] for x in scores[:int(population_size * 0.2)]] 
            
            while len(population) < population_size:
                parent1 = population[random.randint(0, len(population)-1)]
                parent2 = population[random.randint(0, len(population)-1)]
                child = self._crossover(parent1, parent2)
                
                if random.random() < mutation_rate:
                    self._mutate(child)
                
                population.append(child)

        return best_global_routes, best_global_cost, best_global_unvisited