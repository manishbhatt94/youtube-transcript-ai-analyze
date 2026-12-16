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
        Choose a NoteGPT text transcript without timestamps (.txt, up to 256 KiB).
      </p>
      <input
        id="transcript-file"
        name="transcript-file"
        type="file"
        accept=".txt,text/plain"
        aria-describedby="transcript-help"
        onChange={onFileChange}
      />
      {selectedFile && <p className="file-name">Selected: {selectedFile.name}</p>}
      <button type="submit" disabled={!selectedFile || isSubmitting}>
        {isSubmitting ? "Checking transcript…" : "Submit transcript"}
      </button>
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
