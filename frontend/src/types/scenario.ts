/**
 * Scenario Interface - matches API response
 */
export interface Scenario {
  id: number;
  user_id: number;
  title: string;
  img_url: string;
  ai_role: string;
  user_role: string;
  extra_description: string;
  expected_result: string[];
  is_done?: number; // 0 = chưa làm, 1 = đã làm
}

/**
 * Legacy mock data type for backward compatibility
 * @deprecated Use Scenario from API instead
 */
export interface LegacyScenario {
  id: string;
  image: string;
  title: string;
  userRole: string;
  aiRole: string;
  tasks: string[];
  category: string;
  subtitle: string;
  objective: string;
  format: string;
  suggestion: string;
}

/**
 * Convert API Scenario to display format used by components
 */
export function mapScenarioForDisplay(scenario: Scenario): {
  id: string;
  image: string;
  title: string;
  userRole: string;
  aiRole: string;
  tasks: string[];
} {
  return {
    id: String(scenario.id),
    image: scenario.img_url,
    title: scenario.title,
    userRole: scenario.user_role,
    aiRole: scenario.ai_role,
    tasks: scenario.expected_result || [],
  };
}
