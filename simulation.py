import random
import copy
from order import Order
from routeVisualizer import RouteVisualizer 

class DynamicSimulator:
    def __init__(self, aco_solver, order_generator_func=None):
        self.solver = aco_solver
        self.current_time = self.solver.workStartTime
        self.history = []
        self.total_stats = {
            "completed_orders": 0,
            "cancelled_orders": 0,
            "new_orders_added": 0
        }

    def _get_first_trip(self, route):
        try:
            second_zero_idx = route.index(0, 1)
            return route[:second_zero_idx+1]
        except ValueError:
            return route 

    def _simulate_execution(self, planned_routes):
        executed_nodes = []
        max_return_time = self.current_time
        executed_trips_info = []

        for v_idx, route in enumerate(planned_routes):
            if len(route) <= 2: continue 

            first_trip = self._get_first_trip(route)
            
            trip_duration = 0
            for i in range(len(first_trip)-1):
                u, v = first_trip[i], first_trip[i+1]
                trip_duration += self.solver._distanceMatrix[u][v]
            
            # Отримуємо час перезавантаження для конкретної машини (циклічно)
            reload_time = self.solver._transportCnfig[v_idx % len(self.solver._transportCnfig)].reload_time
            
            finish_time = self.current_time + trip_duration + reload_time
            if finish_time > max_return_time:
                max_return_time = finish_time
            
            trip_nodes = [node for node in first_trip if node != 0]
            executed_nodes.extend(trip_nodes)
            
            executed_trips_info.append({
                "vehicle": v_idx,
                "route": first_trip,
                "finish_time": finish_time
            })

        return executed_nodes, max_return_time, executed_trips_info

    def _generate_events(self, executed_nodes, max_return_time):
        to_remove = set(executed_nodes)

        all_indices = range(1, len(self.solver._orderList))
        available_for_cancel = [i for i in all_indices if i not in to_remove]
        
        cancelled = []
        if available_for_cancel and len(available_for_cancel) > 5:
            # 10% шанс скасування, якщо є кого скасовувати
            if random.random() < 0.3: 
                cancelled = random.sample(available_for_cancel, 1)
                to_remove.update(cancelled)
                print(f"  -> ❌ Клієнт скасував замовлення: {cancelled}")

        # Видаляємо виконані та скасовані
        self.solver.deleteFromOrderList(list(to_remove))
        
        self.total_stats["completed_orders"] += len(executed_nodes)
        self.total_stats["cancelled_orders"] += len(cancelled)

        cutoff_time = self.solver.timeWindowInterface.timeStrToMinutes("18:00:00")
        
        # Додаємо нові замовлення, якщо ще не вечір
        if max_return_time < cutoff_time:
            # Випадкова кількість нових замовлень (0, 1 або 2)
            num_new = random.choices([0, 1, 2], weights=[0.5, 0.3, 0.2])[0]
            
            if num_new > 0:
                new_orders = []
                for _ in range(num_new):
                    nx, ny = random.randint(0, 100), random.randint(0, 100)
                    # Генеруємо вікно на основі поточного часу
                    start_h_abs = int((max_return_time // 60) + 8)
                    start_h_abs = min(max(start_h_abs, 9), 19)
                    
                    # ID -1, бо він сам присвоїться або не важливий для логіки індексів
                    new_orders.append(Order(nx, ny, f"{start_h_abs:02d}:00:00", f"{start_h_abs+2:02d}:00:00"))
                
                self.solver.addToOrderList(new_orders)
                print(f"  -> 🔔 Надійшло нових замовлень: {len(new_orders)}")
                self.total_stats["new_orders_added"] += len(new_orders)

    def _format_time(self, mins):
        h = int(mins // 60) + 8
        m = int(mins % 60)
        return f"{h:02d}:{m:02d}"

    def run(self, steps=10, visualize_every_step=True):
        """
        :param steps: Максимальна кількість кроків симуляції
        :param visualize_every_step: Якщо True, показує графік і текст на кожному кроці
        """
        print("=== ПОЧАТОК СИМУЛЯЦІЇ ===")
        
        step = 1
        while step <= steps:
            
            if len(self.solver._orderList) <= 1:
                print("Всі замовлення виконані. Кінець роботи.")
                break
            
            if self.current_time >= self.solver.workEndTime:
                print("Робочий день закінчився.")
                break

            print(f"\n--- Етап {step} | Поточний час: {self._format_time(self.current_time)} ---")
            print(f"Замовлень у черзі: {len(self.solver._orderList) - 1}")

            # 1. ПЛАНУВАННЯ (ACO)
            best_route, cost, unvisited = self.solver.ACO(
                iterations=20, n_ants=15, alpha=1, beta=3, rho=0.1, Q=100, 
                currentTimeForACO=self.current_time
            )
            
            if not best_route:
                print("Неможливо побудувати маршрут. Пропуск ходу (очікування 30 хв).")
                self.current_time += 30
                continue

            # === ІНТЕГРАЦІЯ ВІЗУАЛІЗАЦІЇ ===
            if visualize_every_step:
                print(f"\n>>> Візуалізація етапу {step}")
                # Створюємо візуалізатор з АКТУАЛЬНИМ списком замовлень
                vis = RouteVisualizer(self.solver._orderList, self.solver.timeWindowInterface)
                
                # Виводимо текстовий розклад
                vis.print_text_schedule(best_route, self.solver._distanceMatrix)
                
                # Малюємо графік (це заблокує виконання, доки ви не закриєте вікно)
                print("   (Закрийте вікно графіку, щоб продовжити симуляцію...)")
                vis.plot_solution(best_route)
            # ===============================

            # 2. ВИКОНАННЯ (Execution - тільки перший рейс)
            executed_nodes, next_time, trips_info = self._simulate_execution(best_route)
            
            print(f"✅ Виконано замовлень у цьому раунді: {len(executed_nodes)}")
            # Короткий звіт про виконання
            # for trip in trips_info:
            #     print(f"   Машина {trip['vehicle']+1} повернулась о {self._format_time(trip['finish_time'])}")

            # 3. ПОДІЇ (Events - видалення старих, додавання нових)
            self._generate_events(executed_nodes, next_time)
            
            self.current_time = next_time
            step += 1
            
            self.history.append({
                "step": step,
                "time": self.current_time,
                "executed": executed_nodes
            })

        print("\n=== СИМУЛЯЦІЯ ЗАВЕРШЕНА ===")
        print(f"Всього виконано: {self.total_stats['completed_orders']}")
        print(f"Всього скасовано: {self.total_stats['cancelled_orders']}")
        print(f"Нових додано: {self.total_stats['new_orders_added']}")