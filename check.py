import random
from aco import ACOInterface
from order import Order
from routeVisualizer import RouteVisualizer
from transportConfig import transportConfig

if __name__ == "__main__":
    orders = []
    orders.append(Order(50, 50, "08:00:00", "22:00:00"))

    random.seed(42)
    for i in range(1, 16):
        x = random.randint(0, 100)
        y = random.randint(0, 100)
        h = random.randint(9, 17)
        orders.append(Order(x, y, f"{h:02d}:00:00", f"{h+2:02d}:00:00"))


    fleet = [
        transportConfig(capacity=4, reload_time=30),
        transportConfig(capacity=5, reload_time=30)
    ]

    solver = ACOInterface(
        workStartTime="08:00:00", 
        workEndTime="20:00:00", 
        orderList=orders, 
        transportConfigList=fleet
    )

    best_route, best_cost, unvisited = solver.ACO(
        iterations=50, 
        n_ants=20, 
        alpha=1.0, 
        beta=3.0, 
        rho=0.1, 
        Q=100, 
        currentTimeForACO=0
    )

    print(f"\nFinal Cost: {best_cost:.2f}")
    if unvisited:
        print(f"MISSED CLIENTS: {unvisited}")
    else:
        print("All clients served!")

    visualizer = RouteVisualizer(orders, solver.timeWindowInterface)
    visualizer.print_text_schedule(best_route, solver._distanceMatrix)
    visualizer.plot_solution(best_route)