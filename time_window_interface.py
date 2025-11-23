import order
import numpy as np

class TimeWindowInterface:
    def __init__(self, workStartTime):
        self._workStartTime = workStartTime
        pass
    
    def timeStrToMinutes(self, timeStr: str):
        h_curr, m_curr, _ = map(int, timeStr.split(':'))
        h_start, m_start, _ = map(int, self._workStartTime.split(':'))

        total_minutes_current = h_curr * 60 + m_curr
        total_minutes_start = h_start * 60 + m_start
        
        diff_minutes = total_minutes_current - total_minutes_start

        return diff_minutes
    
    def minutesToTimeStr(self, minutes):
            h_start, m_start, _ = map(int, self._workStartTime.split(':'))
            
            total_minutes = (h_start * 60 + m_start) + minutes
            
            h_new = int(total_minutes // 60)
            m_new = int(total_minutes % 60)
            
            h_new = h_new % 24
            
            return f"{h_new:02d}:{m_new:02d}:00"
