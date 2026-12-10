import type {
  CharacterProfile,
  ConfigForm,
  GenerateRequest,
  ModelConfig,
  RunResponse,
  TestResult,
} from "../types/api";

export class ApiError extends Error {
  constructor(
    message: string,
    public code: string,
    public runId?: string,
  ) {
    super(message);
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response;
  try {
    response = await fetch(
      `${import.meta.env.VITE_API_BASE_URL || ""}/api/v1${path}`,
      {
        ...init,
        headers: { "Content-Type": "application/json", ...init?.headers },
      },
    );
  } catch (error) {
    if (error instanceof DOMException && error.name === "AbortError")
      throw error;
    throw new ApiError(
      "Unable to connect. Please check that the backend is running.",
      "NETWORK_ERROR",
    );
  }
  const body: unknown = await response.json().catch(() => null);
  if (!response.ok) {
    const data = body as {
      message?: string;
      code?: string;
      run_id?: string;
      fields?: string[];
    } | null;
    throw new ApiError(
      (data?.message || "Request failed. Please try again.") +
        (data?.fields?.length ? ` (${data.fields.join(", ")})` : ""),
      data?.code || "REQUEST_FAILED",
      data?.run_id,
    );
  }
  return body as T;
}
const post = (body: unknown): RequestInit => ({
  method: "POST",
  body: JSON.stringify(body),
});
export const api = {
  demo: () => request<CharacterProfile>("/characters/demo"),
  configs: () => request<ModelConfig[]>("/model-configs"),
  createConfig: (form: ConfigForm) =>
    request<ModelConfig>("/model-configs", post(form)),
  updateConfig: (config: ModelConfig, form: ConfigForm) =>
    request<ModelConfig>(`/model-configs/${config.id}`, {
      ...post({ ...form, revision: config.revision }),
      method: "PATCH",
    }),
  testConfig: (config: ModelConfig) =>
    request<TestResult>(
      `/model-configs/${config.id}/test`,
      post({ revision: config.revision }),
    ),
  activateConfig: (config: ModelConfig) =>
    request<ModelConfig>(
      `/model-configs/${config.id}/activate`,
      post({ revision: config.revision }),
    ),
  generate: (body: GenerateRequest, signal: AbortSignal) =>
    request<RunResponse>("/caption-runs", { ...post(body), signal }),
  run: (id: string, signal?: AbortSignal) =>
    request<RunResponse>(`/caption-runs/${encodeURIComponent(id)}`, { signal }),
};
