/**
 * Types for WebSocket Conversation
 */

export interface ScenarioData {
    title: string;
    ai_role: string;
    user_role: string;
    extra_description?: string;
    expected_result?: string[];
}

export type ConnectionState = 
    | 'idle'
    | 'connecting'
    | 'connected'
    | 'disconnected'
    | 'failed'
    | 'reconnecting';

export interface ConversationMessage {
    type: 'connected' | 'ai_response' | 'transcript' | 'status' | 'not_relevant' | 
          'audio_start' | 'audio_end' | 'start_conversation_ack' | 'error' | 'pong';
    content?: string;
    message?: string;
    explanation?: string;
    guidance?: string;
    timestamp?: string;
    format?: string;
    sample_rate?: number;
    size?: number;
    session_id?: number;
    error?: string;
}

