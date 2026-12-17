const API_BASE_URL = "http://localhost:8000";

export type UploadResponse = {
  status: "completed";
  filename: string;
  character_count: number;
  word_count: number;
  summary: string;
  action_items: string[];
  quiz: { question: string; answer: string }[];
  usage: { input_tokens: number; output_tokens: number; total_tokens: number } | null;
};

export async function uploadTranscript(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append("file", file);
  const response = await fetch(`${API_BASE_URL}/api/analyze`, {
    method: "POST",
    body: formData,
  });

  if (!response.ok) {
    const body = (await response.json().catch(() => null)) as {
      detail?: string;
    } | null;
    throw new Error(body?.detail ?? "The transcript could not be uploaded.");
  }

  return (await response.json()) as UploadResponse;
}
