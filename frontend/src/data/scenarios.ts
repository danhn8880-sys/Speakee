/**
 * @deprecated This file contains mock data for the old scenario format.
 * Use Scenario from @/types/scenario and scenarioApi from @/services/scenarioService instead.
 */

import GrabImage from "@/assets/grab.jpg";
import ParadoxImage from "@/assets/paradox.jpg";

/**
 * Legacy Scenario interface for mock/demo pages
 * @deprecated Use Scenario from @/types/scenario instead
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

// Keep Scenario alias for backward compatibility with MockScenarioPage
export type Scenario = LegacyScenario;

/**
 * Mock scenarios for demo/testing purposes
 * @deprecated Use API data instead
 */
export const mockScenarios: LegacyScenario[] = [
  {
    id: "s1",
    image: ParadoxImage,
    title: "Phỏng vấn trực tuyến",
    userRole: "Sinh viên năm cuối CNTT",
    aiRole: "Nhân sự HR của công ty Paradox",
    tasks: [
      "Giới thiệu bản thân và trình bày lý do ứng tuyển",
      "Giải quyết tình huống nghề nghiệp (Problem-solving / Scenario question)",
      "Thể hiện tính cách và đặt câu hỏi ngược lại",
    ],
    category: "Interviewer",
    subtitle: "Vị trí: Interviewee・Thời gian: 7 - 10 phút",
    objective:
      "Luyện tập giới thiệu bản thân, trình bày điểm mạnh/điểm yếu, và trả lời các câu hỏi phỏng vấn cơ bản bằng tiếng Anh.",
    format: "AI interviewer — Lắng nghe & phản hồi",
    suggestion:
      "Trả lời rõ ràng, dùng ví dụ cụ thể. Nhấn nút micro để bắt đầu ghi âm.",
  },
  {
    id: "s2",
    image: GrabImage,
    title: "Luyện giao tiếp cùng khách hàng - Grab",
    userRole: "Nhân viên Grab",
    aiRole: "Nữ du khách nước ngoài",
    tasks: [
      "Giới thiệu tổng quan về thành phố",
      "Luyện tập những câu chào hỏi với khách hàng",
    ],
    category: "Grab Support",
    subtitle: "Vị trí: Grabber・Thời gian: 5 phút",
    objective:
      "Rèn khả năng giao tiếp chuyên nghiệp với khách: trình bày thông tin rõ ràng, xác nhận điểm đón — điểm đến và xử lý yêu cầu một cách lịch sự.",
    format:
      "AI (Khách) — Đưa ra yêu cầu, đặt câu hỏi và phản hồi trong suốt cuộc trò chuyện",
    suggestion:
      "Luôn xác nhận đầy đủ ngày, giờ và địa điểm mà sếp yêu cầu. Nếu có điểm chưa rõ, hãy hỏi lại ngay để tránh nhầm lẫn.",
  },
];