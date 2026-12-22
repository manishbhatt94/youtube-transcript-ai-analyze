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
  focus_status: "not_requested" | "applied" | "partially_applied" | "ignored";
  focus_sentence: string | null;
};

export type Topic = { name: string };
export type TopicsResponse = { topics: Topic[] };

export type EvidencePoint = { text: string; passage_ids: string[] };
export type Passage = {
  id: string;
  text: string;
  start_seconds: number | null;
  end_seconds: number | null;
};

async function postTranscript<T>(path: string, formData: FormData): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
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
      throw new Error(
        typeof body?.detail === "string"
          ? body.detail
          : "Analysis failed. Please try again.",
      );
    }
    throw new Error(
      typeof body?.detail === "string"
        ? body.detail
        : "The transcript could not be processed.",
    );
  }

  return (await response.json()) as T;
}

export function discoverTopics(file: File): Promise<TopicsResponse> {
  const data = new FormData();
  data.append("file", file);
  return postTranscript("/api/topics", data);
}

export function uploadTranscript(
  file: File,
  studyFocus: string,
  topics: Topic[],
): Promise<UploadResponse> {
  const data = new FormData();
  data.append("file", file);
  data.append("study_focus", studyFocus);
  data.append("discovered_topics", JSON.stringify(topics));
  return postTranscript("/api/analyze", data);
}
