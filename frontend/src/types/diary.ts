// src/types/diary.ts

// 1. Wrapper chuẩn cho API Response
export interface ApiResponse<T> {
  status_code: number;
  is_successful: boolean;
  data: T;
  metadata: any;
}

// 2. DAILY DATA TYPES
export interface Session {
  id: number;
  start_time: string;
  duration: number;
  completed_tasks_count: number;
  total_tasks_count: number;
  scenario_name: string;
}

// Đây là dữ liệu thật sự nằm trong data.data của API Daily
export interface DailyData {
  date: string;
  total_tasks_count: number;
  total_duration_minutes: number;
  sessions: Session[];
}

// 3. WEEKLY DATA TYPES
export interface DailyStat {
  date: string;
  day_name: string;
  task_count: number;
  session_count: number;
  fluency: number;
  vocabulary: number;
  pronunciation: number;
  accuracy: number;
  development: number;
  overall: number;
}

export interface WeeklyData {
  week_start: string;
  week_end: string;
  daily_stats: DailyStat[];
  total_tasks_week: number;
  average_overall_week: number;
}

// 4. MONTHLY DATA TYPES
export interface DailyTaskStat {
  date: string;
  completed_tasks_count: number;
}

export interface MonthlyData {
  daily_stats: DailyTaskStat[];
  total_duration_hours: number;
  average_monthly_score: number;
  active_days: number;
}

// 5. STREAK TYPES
export interface StreakResponse {
  month: number;
  year: number;
  streak_count: number;
}