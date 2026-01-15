import { Scenario } from '@/types/scenario';
import { Session } from '@/services/sessionService';

// Mock data generator for testing infinite scroll
export const generateMockScenarios = (page: number, limit: number): Scenario[] => {
  const startId = (page - 1) * limit + 1;
  const mockData: Scenario[] = [];

  for (let i = 0; i < limit; i++) {
    const id = startId + i;
    mockData.push({
      id,
      title: `Mock Scenario ${id} - Page ${page}`,
      description: `This is a mock scenario for testing infinite scroll functionality. Page ${page}, Item ${i + 1}`,
      img_url: null,
      ai_role: 'AI Assistant',
      user_role: 'User',
      is_system: true,
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    });
  }

  return mockData;
};

// Mock sessions generator for testing infinite scroll
export const generateMockSessions = (page: number, limit: number): Session[] => {
  const startId = (page - 1) * limit + 1;
  const mockData: Session[] = [];

  const scenarios = [
    { id: 1, title: 'Phỏng vấn vị trí BE', img_url: null, ai_role: 'Interviewer', user_role: 'Ứng viên' },
    { id: 2, title: 'Đặt xe Grab', img_url: null, ai_role: 'Grab Support', user_role: 'Khách hàng' },
    { id: 3, title: 'Họp với sếp', img_url: null, ai_role: 'Manager', user_role: 'Nhân viên' },
    { id: 4, title: 'Thảo luận với đồng nghiệp', img_url: null, ai_role: 'Colleague', user_role: 'Team member' },
  ];

  for (let i = 0; i < limit; i++) {
    const id = startId + i;
    const scenario = scenarios[i % scenarios.length];
    const daysAgo = Math.floor(i / 2);
    const startTime = new Date();
    startTime.setDate(startTime.getDate() - daysAgo);
    
    mockData.push({
      id,
      scenario_id: scenario.id,
      start_time: startTime.toISOString(),
      end_time: new Date(startTime.getTime() + 15 * 60000).toISOString(),
      last_active: startTime.toISOString(),
      scenario: scenario,
      overall_score: Math.floor(Math.random() * 40) + 60, // Score 60-100
    });
  }

  return mockData;
};

// Total mock items to simulate
export const TOTAL_MOCK_ITEMS = 50; // Change this to test different scenarios
export const TOTAL_MOCK_SESSIONS = 50; // Total mock sessions
