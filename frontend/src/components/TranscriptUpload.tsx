import type { ChangeEvent, FormEvent } from "react";
import type { UploadResponse } from "../api";

type TranscriptUploadProps = {
  selectedFile: File | null;
  isSubmitting: boolean;
  error: string | null;
  accepted: UploadResponse | null;
  onFileChange: (event: ChangeEvent<HTMLInputElement>) => void;
  onSubmit: (event: FormEvent<HTMLFormElement>) => void;
};

export function TranscriptUpload({
  selectedFile,
  isSubmitting,
  error,
  accepted,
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
      <button type="submit" disabled={!selectedFile || isSubmitting}>
        {isSubmitting && <span className="button-spinner" aria-hidden="true" />}
        {isSubmitting ? "Analyzing transcript…" : "Generate learning materials"}
      </button>
      {isSubmitting && (
        <p className="form-message loading" role="status" aria-live="polite">
          Analysis can take up to 90 seconds while the model processes the transcript.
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
