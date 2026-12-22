import type { ChangeEvent, FormEvent } from "react";
import type { TopicsResponse, UploadResponse } from "../api";

type TranscriptUploadProps = {
  selectedFile: File | null;
  isSubmitting: boolean;
  error: string | null;
  accepted: UploadResponse | null;
  topics: TopicsResponse | null;
  studyFocus: string;
  onFocusChange: (value: string) => void;
  onFileChange: (event: ChangeEvent<HTMLInputElement>) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
};

export function TranscriptUpload({
  selectedFile,
  isSubmitting,
  error,
  accepted,
  topics,
  studyFocus,
  onFocusChange,
  onFileChange,
  onSubmit,
}: TranscriptUploadProps) {
  return (
    <form className="upload-panel" onSubmit={onSubmit}>
      <label className="file-label" htmlFor="transcript-file">
        Transcript file
      </label>
      <p className="file-help" id="transcript-help">
        Choose a text transcript or SRT subtitles (.txt or .srt, up to 256 KiB).
      </p>
      <input
        id="transcript-file"
        name="transcript-file"
        type="file"
        accept=".txt,.srt,text/plain"
        aria-describedby="transcript-help"
        disabled={isSubmitting}
        onChange={onFileChange}
      />
      {selectedFile && <p className="file-name">Selected: {selectedFile.name}</p>}
      {topics && (
        <div className="focus-panel">
          <p className="file-help">Topics identified in this transcript</p>
          <ul className="topic-list">
            {topics.topics.map((topic, index) => (
              <li key={index}>{topic.name}</li>
            ))}
          </ul>
          <label className="file-label" htmlFor="study-focus">
            Study focus (optional)
          </label>
          <p className="file-help" id="focus-help">
            Name the themes you want to study. Only topics supported by the transcript
            will be used.
          </p>
          <textarea
            id="study-focus"
            value={studyFocus}
            onChange={(event) => onFocusChange(event.target.value)}
            maxLength={300}
            rows={3}
            disabled={isSubmitting}
            aria-describedby="focus-help"
            placeholder="Focus on practical applications and common mistakes."
          />
        </div>
      )}
      <button type="submit" disabled={!selectedFile || isSubmitting}>
        {isSubmitting && <span className="button-spinner" aria-hidden="true" />}
        {isSubmitting
          ? "Processing…"
          : topics
            ? "Generate learning materials"
            : "Analyze transcript"}
      </button>
      {isSubmitting && (
        <p className="form-message loading" role="status" aria-live="polite">
          The model is processing the transcript. This may take a while.
        </p>
      )}
      {error && (
        <p className="form-message error" role="alert">
          {error}
        </p>
      )}
      {accepted && (
        <p className="form-message success" role="status">
          Transcript accepted ({accepted.word_count.toLocaleString()} words after
          normalization).
        </p>
      )}
    </form>
  );
}
