import axiosClient from './AxiosClient';

export interface TrackingPoint {
    label: string;  // e.g., "08:00", "2024-01-14", "January"
    count: number;
    total_duration: number;  // in minutes
}

export interface TrackingResponse {
    total_sessions: number;
    total_duration: number;  // in minutes
    chart_data: TrackingPoint[];
}

export interface StreakResponse {
    month: number;
    year: number;
    streak_count: number;
}

export const trackingApi = {
    /**
     * Get tracking data for a specific day
     */
    getByDay: async (date: string): Promise<TrackingResponse> => {
        const response = await axiosClient.get<TrackingResponse>(
            `/tracking/byday?date=${date}`
        );
        return response.data;
    },

    /**
     * Get tracking data for a specific week
     */
    getByWeek: async (date: string): Promise<TrackingResponse> => {
        const response = await axiosClient.get<TrackingResponse>(
            `/tracking/byweek?date=${date}`
        );
        return response.data;
    },

    /**
     * Get tracking data for a specific month
     */
    getByMonth: async (month: number, year: number): Promise<TrackingResponse> => {
        const response = await axiosClient.get<TrackingResponse>(
            `/tracking/bymonth?month=${month}&year=${year}`
        );
        return response.data;
    },

    /**
     * Get tracking data for a specific year
     */
    getByYear: async (year: number): Promise<TrackingResponse> => {
        const response = await axiosClient.get<TrackingResponse>(
            `/tracking/byyear?year=${year}`
        );
        return response.data;
    },

    /**
     * Get streak count for a specific month
     */
    getMonthlyStreak: async (month?: number, year?: number): Promise<StreakResponse> => {
        const params = new URLSearchParams();
        if (month) params.append('month', month.toString());
        if (year) params.append('year', year.toString());

        const response = await axiosClient.get<StreakResponse>(
            `/tracking/streak${params.toString() ? `?${params.toString()}` : ''}`
        );
        return response.data;
    },
};
