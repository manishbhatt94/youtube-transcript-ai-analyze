import { useEffect, useState } from "react";
import type { ChangeEvent, FormEvent } from "react";
import {
  discoverTopics,
  uploadTranscript,
  type TopicsResponse,
  type UploadResponse,
} from "./api";
import { BackendStatus } from "./components/BackendStatus";
import { TranscriptUpload } from "./components/TranscriptUpload";
import { AnalysisResults } from "./components/AnalysisResults";

type BackendStatus = "checking" | "connected" | "unavailable";

export function App() {
  const [backendStatus, setBackendStatus] = useState<BackendStatus>("checking");
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [accepted, setAccepted] = useState<UploadResponse | null>(null);
  const [topics, setTopics] = useState<TopicsResponse | null>(null);
  const [studyFocus, setStudyFocus] = useState("");

  useEffect(() => {
    fetch("http://localhost:8000/api/health")
      .then((response) => {
        if (!response.ok) throw new Error("Backend health check failed");
        return response.json() as Promise<{ status: string }>;
      })
      .then((data) => {
        setBackendStatus(data.status === "ok" ? "connected" : "unavailable");
      })
      .catch(() => setBackendStatus("unavailable"));
  }, []);

  function handleFileChange(event: ChangeEvent<HTMLInputElement>) {
    const file = event.target.files?.[0] ?? null;
    setError(null);
    setAccepted(null);
    setTopics(null);
    setStudyFocus("");
    if (file && !/\.(txt|srt)$/i.test(file.name)) {
      setSelectedFile(null);
      setError("Please choose a .txt or .srt transcript file.");
      return;
    }
    if (file && file.size > 256 * 1024) {
      setSelectedFile(null);
      setError("The transcript must be 256 KiB or smaller.");
      return;
    }
    setSelectedFile(file);
  }

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedFile) return;
    setIsSubmitting(true);
    setError(null);
    setAccepted(null);
    try {
      if (!topics) {
        setTopics(await discoverTopics(selectedFile));
      } else {
        setAccepted(
          await uploadTranscript(selectedFile, studyFocus.trim(), topics.topics),
        );
      }
    } catch (uploadError) {
      setError(uploadError instanceof Error ? uploadError.message : "Upload failed.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="page-shell">
      <section className="hero-card" aria-labelledby="app-title">
        <p className="eyebrow">AI learning project</p>
        <h1 id="app-title">Transcript Learning Assistant</h1>
        <p className="intro">
          Turn an English video transcript into a summary, actionable items, and a short
          quiz.
        </p>
        <BackendStatus status={backendStatus} />
        <TranscriptUpload
          selectedFile={selectedFile}
          isSubmitting={isSubmitting}
          error={error}
          accepted={accepted}
          topics={topics}
          studyFocus={studyFocus}
          onFocusChange={(value) => {
            setStudyFocus(value);
            setError(null);
          }}
          onFileChange={handleFileChange}
          onSubmit={handleSubmit}
        />
        {accepted && <AnalysisResults result={accepted} />}
      </section>
    </main>
  );
}
