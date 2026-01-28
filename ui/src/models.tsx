// Models available from config.yml
export const BEDROCK_MODELS: readonly string[] = [
  "anthropic.claude-3-5-sonnet-20240620-v1:0",
  "anthropic.claude-3-sonnet-20240229-v1:0",
  "us.anthropic.claude-3-7-sonnet-20250219-v1:0",
  "us.anthropic.claude-sonnet-4-20250514-v1:0",
  "us.anthropic.claude-opus-4-20250514-v1:0",
  "us.anthropic.claude-3-5-sonnet-20241022-v2:0",
  "amazon.nova-premier-v1:0"
] as const;

// Model name mapping
export const MODEL_NAMES: Record<string, string> = {
  "anthropic.claude-3-5-sonnet-20240620-v1:0": "Claude 3.5 Sonnet",
  "anthropic.claude-3-sonnet-20240229-v1:0": "Claude 3 Sonnet",
  "us.anthropic.claude-3-7-sonnet-20250219-v1:0": "Claude 3.7 Sonnet",
  "us.anthropic.claude-sonnet-4-20250514-v1:0": "Claude Sonnet 4",
  "us.anthropic.claude-opus-4-20250514-v1:0": "Claude Opus 4",
  "us.anthropic.claude-3-5-sonnet-20241022-v2:0": "Claude 3.5 Sonnet v2",
  "amazon.nova-premier-v1:0": "Nova Premier"
};

// Default model (first in the list)
export const DEFAULT_MODEL: string = BEDROCK_MODELS[0];
