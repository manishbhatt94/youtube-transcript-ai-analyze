const API_BASE_URL = "http://localhost:8000";

export type UploadResponse = {
  status: "completed";
  filename: string;
  character_count: number;
  word_count: number;
  summary_points: EvidencePoint[];
  action_items: EvidencePoint[];
  quiz: { question: string; answer: string; passage_ids: string[] }[];
  quiz_insufficient_reason: string | null;
  passages: Record<string, Passage>;
  prompt_version: string;
  model: string;
  latency_ms: number;
  usage: { input_tokens: number; output_tokens: number; total_tokens: number } | null;
};

export type EvidencePoint = { text: string; passage_ids: string[] };
export type Passage = {
  id: string;
  text: string;
  start_seconds: number | null;
  end_seconds: number | null;
};

export async function uploadTranscript(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/api/analyze`, {
      method: "POST",
      body: formData,
    });
  } catch {
    throw new Error("Could not reach the backend. Check that FastAPI is running.");
  }

  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as {
      detail?: string;
    } | null;
    if (response.status >= 500) {
      throw new Error(body?.detail ?? "Analysis failed. Please try again.");
    }
    throw new Error(body?.detail ?? "The transcript could not be processed.");
  }

  return (await response.json()) as UploadResponse;
}
