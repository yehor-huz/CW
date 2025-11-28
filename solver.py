import math
from order import Order


class Solver:
    def __init__(self, orderList: list[Order]):
        self.orderList = orderList
        self.distanceMatrix = self.formDistanceMatrix(orderList)
        pass

    def formDistanceMatrix(self, orderList: list[Order]):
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
    
    def addToOrderList(self, newOrders: list[Order]):
        self.orderList.extend(newOrders)
        self.distanceMatrix = self.formDistanceMatrix(self.orderList)
        self.population = []

    def deleteFromOrderList(self, indexList: list[int]):
        count = 0
        for index in sorted(indexList, reverse=True):
            if 0 < index < len(self.orderList):
                del self.orderList[index]
                count += 1
        self.distanceMatrix = self.formDistanceMatrix(self.orderList)
        self.population = []
        return count