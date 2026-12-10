export interface Rule {
  id: string;
  text: string;
}
export interface CharacterProfile {
  id: string;
  version: number;
  name: string;
  facts: Rule[];
  voice_rules: Rule[];
  boundaries: Rule[];
  allowed_creativity: string;
  max_sentences: number;
  max_emojis: number;
}
export interface GenerateRequest {
  character: CharacterProfile;
  topic: string;
  platform: "xiaohongshu" | "instagram";
  language: "zh-CN" | "en";
}
export interface ReviewIssue {
  type: string;
  excerpt: string;
  rule_id: string;
  reason: string;
  suggestion: string;
}
export interface CaptionResult {
  caption: { id: string; text: string };
  review: {
    caption_id: string;
    status: "pass" | "off_character" | "unknown";
    review_complete: boolean;
    issues: ReviewIssue[];
    error_code: string | null;
  };
}
export interface RunResponse {
  run_id: string;
  status: string;
  request_snapshot: GenerateRequest;
  model_config_snapshot: { name: string; model_name: string; revision: number };
  results: CaptionResult[];
  errors: { code: string; message: string }[];
  usage: { calls?: number; input_tokens?: number; output_tokens?: number };
  created_at: string;
  finished_at: string | null;
}
export interface ModelConfig {
  id: string;
  name: string;
  protocol: string;
  base_url: string;
  model_name: string;
  output_method: "json_schema" | "function_calling";
  timeout_seconds: number;
  revision: number;
  tested_revision: number | null;
  test_status: string;
  tested_at: string | null;
  is_active: boolean;
  has_api_key: boolean;
}
export interface ConfigForm {
  name: string;
  base_url: string;
  model_name: string;
  api_key: string;
  output_method: "json_schema" | "function_calling";
  timeout_seconds: number;
}
export interface TestResult {
  status: string;
  latency_ms: number;
  message: string;
  revision: number;
}
