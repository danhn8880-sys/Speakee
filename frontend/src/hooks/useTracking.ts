import { useQuery } from '@tanstack/react-query';
import { trackingApi, TrackingResponse, StreakResponse } from '@/services/trackingService';

export function useMonthlyTracking(month: number, year: number) {
    return useQuery<TrackingResponse>({
        queryKey: ['tracking', 'monthly', month, year],
        queryFn: () => trackingApi.getByMonth(month, year),
        staleTime: 5 * 60 * 1000, // 5 minutes
    });
}

export function useWeeklyTracking(date: string) {
    return useQuery<TrackingResponse>({
        queryKey: ['tracking', 'weekly', date],
        queryFn: () => trackingApi.getByWeek(date),
        staleTime: 5 * 60 * 1000,
    });
}

export function useDailyTracking(date: string) {
    return useQuery<TrackingResponse>({
        queryKey: ['tracking', 'daily', date],
        queryFn: () => trackingApi.getByDay(date),
        staleTime: 5 * 60 * 1000,
    });
}

export function useMonthlyStreak(month?: number, year?: number) {
    return useQuery<StreakResponse>({
        queryKey: ['tracking', 'streak', month, year],
        queryFn: () => trackingApi.getMonthlyStreak(month, year),
        staleTime: 5 * 60 * 1000,
    });
}
