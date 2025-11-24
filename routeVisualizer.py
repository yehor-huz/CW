import matplotlib.pyplot as plt
import math
from time_window_interface import TimeWindowInterface
from order import Order

class RouteVisualizer:
    def __init__(self, orders: list[Order], timeWindowInterface: TimeWindowInterface):
        self._orders = orders
        self._twi = timeWindowInterface

    def _minutes_to_str(self, minutes):
        start_time_str = getattr(self._twi, '_workStartTime', "08:00:00") 
        
        h_start, m_start, _ = map(int, start_time_str.split(':'))
        total_minutes = (h_start * 60 + m_start) + minutes
        
        h = int(total_minutes // 60) % 24
        m = int(total_minutes % 60)
        return f"{h:02d}:{m:02d}"

    def plot_solution(self, solution: list[list[int]]):

        if not solution:
            print("No solution")
            return

        plt.figure(figsize=(12, 10))
        
        coords = [o.getCoordinates() for o in self._orders]
        X, Y = zip(*coords)
        

        plt.scatter(X[1:], Y[1:], c='black', s=40, zorder=5)
        plt.scatter(X[0], Y[0], c='red', s=200, marker='s', label='Депо', zorder=10)
        
        for i, (x, y) in enumerate(coords):
            plt.text(x + 1, y + 1, str(i), fontsize=10, color='darkblue', fontweight='bold')
        
        colors = ['blue', 'green', 'orange', 'purple', 'cyan', 'brown', 'olive', 'pink']
        
        for v_idx, route in enumerate(solution):
            if len(route) <= 1: 
                continue
            
            c = colors[v_idx % len(colors)]

            trip_segments = []
            curr_segment = [route[0]]
            
            for node in route[1:]:
                curr_segment.append(node)
                if node == 0:
                    trip_segments.append(curr_segment)

                    curr_segment = [0]

            for t_idx, segment in enumerate(trip_segments):
                seg_x = [coords[n][0] for n in segment]
                seg_y = [coords[n][1] for n in segment]

                linestyle = '-'
                

                label = f'Транспорт {v_idx + 1}' if t_idx == 0 else None
                

                plt.plot(seg_x, seg_y, color=c, linestyle=linestyle, linewidth=2, label=label, alpha=0.8)

                if len(segment) > 1:
                    mid = len(segment) // 2
                    p1_x, p1_y = seg_x[mid-1], seg_y[mid-1]
                    p2_x, p2_y = seg_x[mid], seg_y[mid]
                    
                    plt.arrow(p1_x, p1_y, p2_x - p1_x, p2_y - p1_y, 
                              head_width=1.5, length_includes_head=True, color=c)

        plt.title("Мапа маршрутів")
        plt.xlabel("X")
        plt.ylabel("Y")
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.show()

    def print_text_schedule(self, solution: list[list[int]], distance_matrix):
        
        for v_idx, route in enumerate(solution):
            if len(route) <= 1: continue
            
            print(f"\nТранспорт №{v_idx + 1}")
            print(f"{'Звідки -> куди':<15} | {'Час прибуття':<10} | {'Вікно замовлення':<15}")
            print("-" * 45)
            
            current_time = 0.0 
            
            for i in range(len(route) - 1):
                u, v = route[i], route[i+1]
                
                travel_time = distance_matrix[u][v]
                arrival_time = current_time + travel_time
                
                if v == 0:
                    arr_str = self._minutes_to_str(arrival_time)
                    print(f"{u:<3} -> Депо      | {arr_str:<10} | -")
                    current_time = arrival_time 
                else:
  
                    tw_str = self._orders[v].getTimeWindow()
                    
                    win_start_min = self._twi.timeStrToMinutes(tw_str[0])
                    
                    actual_start = max(arrival_time, win_start_min)
                    
                    arr_str = self._minutes_to_str(arrival_time)
                    win_display = f"{tw_str[0]}-{tw_str[1]}"
                    
                    print(f"{u:<3} -> {v:<3} Замовлення | {arr_str:<10} | {win_display:<15}")
                    
                    current_time = actual_start